from django.contrib import admin
from .models import Roommate, Expense, SplitDetail, BorrowTransaction, Settlement

@admin.register(Roommate)
class RoommateAdmin(admin.ModelAdmin):
    list_display = ['name', 'color', 'created_at']

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['title', 'amount', 'paid_by', 'date', 'split_type']
    list_filter = ['paid_by', 'split_type', 'date']
    search_fields = ['title', 'notes']

@admin.register(SplitDetail)
class SplitDetailAdmin(admin.ModelAdmin):
    list_display = ['expense', 'roommate', 'share_amount']

@admin.register(BorrowTransaction)
class BorrowAdmin(admin.ModelAdmin):
    list_display = ['borrower', 'lender', 'amount', 'date', 'status']

@admin.register(Settlement)
class SettlementAdmin(admin.ModelAdmin):
    list_display = ['payer', 'receiver', 'amount', 'date']
