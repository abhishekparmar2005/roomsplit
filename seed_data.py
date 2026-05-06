"""
Run this to add sample data: python seed_data.py
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from expenses.models import Roommate, Expense, SplitDetail, BorrowTransaction
from decimal import Decimal
from datetime import date, timedelta

print("Creating roommates...")
r1, _ = Roommate.objects.get_or_create(name='You', defaults={'color': '#7c6af7'})
r2, _ = Roommate.objects.get_or_create(name='Rahul', defaults={'color': '#e63946'})
r3, _ = Roommate.objects.get_or_create(name='Aman', defaults={'color': '#2ec27e'})

today = date.today()

expenses_data = [
    ('Grocery run', 900, r1, [r1, r2, r3]),
    ('Pizza night', 650, r2, [r1, r2]),
    ('Electricity bill', 1200, r1, [r1, r2, r3]),
    ('Milk & bread', 120, r3, [r1, r2, r3]),
    ('Internet bill', 800, r2, [r1, r2, r3]),
    ('Household supplies', 430, r1, [r1, r3]),
]

print("Creating expenses...")
for i, (title, amount, paid_by, split_among) in enumerate(expenses_data):
    e, created = Expense.objects.get_or_create(
        title=title,
        defaults={
            'amount': Decimal(amount),
            'paid_by': paid_by,
            'date': today - timedelta(days=i*2),
            'split_type': 'all' if len(split_among) == 3 else 'two' if len(split_among) == 2 else 'one'
        }
    )
    if created:
        n = len(split_among)
        share = Decimal(amount) / n
        for r in split_among:
            SplitDetail.objects.create(expense=e, roommate=r, share_amount=round(share, 2))

print("Creating borrow transaction...")
BorrowTransaction.objects.get_or_create(
    borrower=r2, lender=r1,
    defaults={'amount': Decimal('500'), 'reason': 'Auto rickshaw fare', 'date': today - timedelta(days=3)}
)

print("✅ Sample data created! You, Rahul, Aman + 6 expenses + 1 borrow.")
