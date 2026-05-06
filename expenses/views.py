from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum, Q
from django.utils import timezone
from django.http import HttpResponse
from datetime import date, timedelta
import json
from decimal import Decimal
from .models import Roommate, Expense, SplitDetail, BorrowTransaction, Settlement
from .forms import ExpenseForm, BorrowForm, SettlementForm, RoommateForm


def calculate_balances():
    """
    Calculate net balances between all roommates.
    Returns a dict of {roommate_id: net_amount} and simplified who-owes-whom list.
    """
    roommates = Roommate.objects.all()
    # net[id] = how much this person is owed (positive) or owes (negative)
    net = {r.id: Decimal('0') for r in roommates}

    # From expenses: payer gains credit, each person in split gains debt
    for expense in Expense.objects.prefetch_related('splits').all():
        net[expense.paid_by_id] += expense.amount
        for split in expense.splits.all():
            net[split.roommate_id] -= split.share_amount

    # From borrow transactions
    for bt in BorrowTransaction.objects.filter(status='pending'):
        net[bt.lender_id] += bt.amount
        net[bt.borrower_id] -= bt.amount

    # From settlements: payer loses credit (they paid someone back)
    for s in Settlement.objects.all():
        net[s.payer_id] -= s.amount
        net[s.receiver_id] += s.amount

    # Simplify: who owes whom
    debts = []
    positive = [(id, amt) for id, amt in net.items() if amt > 0]
    negative = [(id, amt) for id, amt in net.items() if amt < 0]

    pi, ni = 0, 0
    pos = list(positive)
    neg = list(negative)

    while pi < len(pos) and ni < len(neg):
        p_id, p_amt = pos[pi]
        n_id, n_amt = neg[ni]
        settle = min(p_amt, -n_amt)
        if settle > Decimal('0.01'):
            debts.append({
                'from_id': n_id,
                'to_id': p_id,
                'amount': settle,
                'from': Roommate.objects.get(id=n_id),
                'to': Roommate.objects.get(id=p_id),
            })
        pos[pi] = (p_id, p_amt - settle)
        neg[ni] = (n_id, n_amt + settle)
        if pos[pi][1] < Decimal('0.01'):
            pi += 1
        if neg[ni][1] > Decimal('-0.01'):
            ni += 1

    return net, debts


def dashboard(request):
    """Main dashboard with summary, balances, and recent entries."""
    roommates = Roommate.objects.all()
    recent_expenses = Expense.objects.select_related('paid_by').prefetch_related('splits__roommate')[:10]
    recent_borrows = BorrowTransaction.objects.select_related('borrower', 'lender').filter(status='pending')[:5]

    net, debts = calculate_balances()

    # Monthly summary (current month)
    today = date.today()
    month_expenses = Expense.objects.filter(date__year=today.year, date__month=today.month)
    month_total = month_expenses.aggregate(Sum('amount'))['amount__sum'] or 0

    # Per-person totals
    roommate_summaries = []
    for r in roommates:
        roommate_summaries.append({
            'roommate': r,
            'total_paid': r.total_paid(),
            'net': net.get(r.id, Decimal('0')),
        })

    context = {
        'roommates': roommates,
        'recent_expenses': recent_expenses,
        'recent_borrows': recent_borrows,
        'debts': debts,
        'month_total': month_total,
        'roommate_summaries': roommate_summaries,
        'total_expenses': Expense.objects.aggregate(Sum('amount'))['amount__sum'] or 0,
    }
    return render(request, 'expenses/dashboard.html', context)


def add_expense(request):
    """Quick expense entry form."""
    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.save()

            # Handle splits
            split_with = request.POST.getlist('split_with')
            if split_with:
                n = len(split_with)
                share = expense.amount / n
                for rid in split_with:
                    SplitDetail.objects.create(
                        expense=expense,
                        roommate_id=int(rid),
                        share_amount=round(share, 2)
                    )
            messages.success(request, f'Expense "{expense.title}" added!')
            return redirect('dashboard')
    else:
        form = ExpenseForm()

    roommates = Roommate.objects.all()
    return render(request, 'expenses/add_expense.html', {'form': form, 'roommates': roommates})


def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.save()
            # Rebuild splits
            expense.splits.all().delete()
            split_with = request.POST.getlist('split_with')
            if split_with:
                n = len(split_with)
                share = expense.amount / n
                for rid in split_with:
                    SplitDetail.objects.create(
                        expense=expense,
                        roommate_id=int(rid),
                        share_amount=round(share, 2)
                    )
            messages.success(request, 'Expense updated!')
            return redirect('expense_history')
    else:
        form = ExpenseForm(instance=expense)
    current_split_ids = list(expense.splits.values_list('roommate_id', flat=True))
    roommates = Roommate.objects.all()
    return render(request, 'expenses/add_expense.html', {
        'form': form, 'roommates': roommates,
        'edit': True, 'expense': expense,
        'current_split_ids': current_split_ids
    })


def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        title = expense.title
        expense.delete()
        messages.success(request, f'"{title}" deleted.')
    return redirect('expense_history')


def expense_history(request):
    """List all expenses with search and date filter."""
    expenses = Expense.objects.select_related('paid_by').prefetch_related('splits__roommate')
    query = request.GET.get('q', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    paid_by = request.GET.get('paid_by', '')

    if query:
        expenses = expenses.filter(Q(title__icontains=query) | Q(notes__icontains=query))
    if date_from:
        expenses = expenses.filter(date__gte=date_from)
    if date_to:
        expenses = expenses.filter(date__lte=date_to)
    if paid_by:
        expenses = expenses.filter(paid_by_id=paid_by)

    roommates = Roommate.objects.all()
    return render(request, 'expenses/history.html', {
        'expenses': expenses,
        'roommates': roommates,
        'query': query,
        'date_from': date_from,
        'date_to': date_to,
        'paid_by': paid_by,
    })


def add_borrow(request):
    """Record a borrow/lend transaction."""
    if request.method == 'POST':
        form = BorrowForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Borrow transaction recorded!')
            return redirect('dashboard')
    else:
        form = BorrowForm()
    return render(request, 'expenses/add_borrow.html', {'form': form})


def settle_up(request):
    """Settle debt between two roommates."""
    net, debts = calculate_balances()
    if request.method == 'POST':
        form = SettlementForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Settlement recorded! Balances updated.')
            return redirect('dashboard')
    else:
        form = SettlementForm()
    roommates = Roommate.objects.all()
    return render(request, 'expenses/settle_up.html', {
        'form': form, 'debts': debts, 'roommates': roommates
    })


def manage_roommates(request):
    """Add/view roommates."""
    if request.method == 'POST':
        form = RoommateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Roommate added!')
            return redirect('manage_roommates')
    else:
        form = RoommateForm()
    roommates = Roommate.objects.all()
    return render(request, 'expenses/roommates.html', {'form': form, 'roommates': roommates})


def delete_roommate(request, pk):
    roommate = get_object_or_404(Roommate, pk=pk)
    if request.method == 'POST':
        roommate.delete()
        messages.success(request, 'Roommate removed.')
    return redirect('manage_roommates')


def monthly_summary(request):
    """Monthly breakdown of expenses."""
    today = date.today()
    year = int(request.GET.get('year', today.year))
    month = int(request.GET.get('month', today.month))

    expenses = Expense.objects.filter(date__year=year, date__month=month).select_related('paid_by')
    total = expenses.aggregate(Sum('amount'))['amount__sum'] or 0

    roommates = Roommate.objects.all()
    per_person = {}
    for r in roommates:
        paid = expenses.filter(paid_by=r).aggregate(Sum('amount'))['amount__sum'] or 0
        owed = SplitDetail.objects.filter(expense__in=expenses, roommate=r).aggregate(Sum('share_amount'))['share_amount__sum'] or 0
        per_person[r.name] = {'paid': paid, 'owed': owed, 'net': float(paid) - float(owed)}

    # Build month navigation
    months = []
    for m in range(1, 13):
        months.append({'value': m, 'label': date(2000, m, 1).strftime('%B')})

    return render(request, 'expenses/monthly.html', {
        'expenses': expenses, 'total': total,
        'per_person': per_person, 'year': year, 'month': month,
        'months': months,
        'month_name': date(year, month, 1).strftime('%B %Y'),
        'years': range(today.year - 2, today.year + 1),
    })


def export_pdf(request):
    """Export current balance summary as PDF."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        import io

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        story.append(Paragraph("RoomSplit — Expense Summary", styles['Title']))
        story.append(Paragraph(f"Generated: {date.today().strftime('%d %B %Y')}", styles['Normal']))
        story.append(Spacer(1, 20))

        net, debts = calculate_balances()
        roommates = Roommate.objects.all()

        # Balance table
        story.append(Paragraph("Current Balances", styles['Heading2']))
        data = [['Name', 'Total Paid', 'Net Balance']]
        for r in roommates:
            n = net.get(r.id, Decimal('0'))
            data.append([r.name, f'₹{r.total_paid():.2f}', f'₹{n:.2f}'])
        t = Table(data, colWidths=[200, 150, 150])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
        ]))
        story.append(t)
        story.append(Spacer(1, 20))

        # Who owes whom
        story.append(Paragraph("Who Owes Whom", styles['Heading2']))
        if debts:
            debt_data = [['From', 'To', 'Amount']]
            for d in debts:
                debt_data.append([d['from'].name, d['to'].name, f'₹{d["amount"]:.2f}'])
            t2 = Table(debt_data, colWidths=[200, 150, 150])
            t2.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e63946')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ]))
            story.append(t2)
        else:
            story.append(Paragraph("All settled up! No outstanding debts.", styles['Normal']))

        story.append(Spacer(1, 20))

        # Recent expenses
        story.append(Paragraph("Recent Expenses (Last 20)", styles['Heading2']))
        exp_data = [['Date', 'Title', 'Paid By', 'Amount']]
        for e in Expense.objects.select_related('paid_by')[:20]:
            exp_data.append([e.date.strftime('%d %b'), e.title, e.paid_by.name, f'₹{e.amount}'])
        t3 = Table(exp_data, colWidths=[80, 220, 120, 80])
        t3.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
        ]))
        story.append(t3)

        doc.build(story)
        buffer.seek(0)
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="roomsplit_{date.today()}.pdf"'
        return response
    except ImportError:
        messages.error(request, 'ReportLab not installed. Run: pip install reportlab')
        return redirect('dashboard')
