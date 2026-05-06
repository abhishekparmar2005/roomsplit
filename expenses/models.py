from django.db import models
from django.utils import timezone


class Roommate(models.Model):
    """Represents a person in the shared household."""
    name = models.CharField(max_length=100)
    color = models.CharField(max_length=7, default='#6C63FF')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    def total_paid(self):
        return sum(e.amount for e in self.paid_expenses.all())

    def total_owed(self):
        total = 0
        for split in self.splits.all():
            total += split.share_amount
        return total

    def net_balance(self):
        """Positive = others owe this person. Negative = this person owes others."""
        return float(self.total_paid()) - float(self.total_owed())


class Expense(models.Model):
    SPLIT_CHOICES = [
        ('one', 'Only Me'),
        ('two', 'Split 2 Ways'),
        ('all', 'Split 3 Ways'),
        ('custom', 'Custom'),
    ]
    title = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField(default=timezone.now)
    paid_by = models.ForeignKey(Roommate, on_delete=models.CASCADE, related_name='paid_expenses')
    split_type = models.CharField(max_length=10, choices=SPLIT_CHOICES, default='all')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.title} - ₹{self.amount}"


class SplitDetail(models.Model):
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name='splits')
    roommate = models.ForeignKey(Roommate, on_delete=models.CASCADE, related_name='splits')
    share_amount = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.roommate} owes ₹{self.share_amount} for {self.expense.title}"


class BorrowTransaction(models.Model):
    STATUS_CHOICES = [('pending', 'Pending'), ('settled', 'Settled')]
    borrower = models.ForeignKey(Roommate, on_delete=models.CASCADE, related_name='borrowed_transactions')
    lender = models.ForeignKey(Roommate, on_delete=models.CASCADE, related_name='lent_transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.CharField(max_length=200, blank=True)
    date = models.DateField(default=timezone.now)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']


class Settlement(models.Model):
    payer = models.ForeignKey(Roommate, on_delete=models.CASCADE, related_name='settlements_made')
    receiver = models.ForeignKey(Roommate, on_delete=models.CASCADE, related_name='settlements_received')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField(default=timezone.now)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']
