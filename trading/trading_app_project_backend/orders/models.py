from django.db import models

from django.db import models
from django.conf import settings # To get AUTH_USER_MODEL
import uuid # For generating UUIDs for transaction_id

class Transaction(models.Model):
    TRANSACTION_TYPES = (
        ('BUY', 'Buy'),
        ('SELL', 'Sell'),
    )
    TRANSACTION_STATUSES = (
        ('COMPLETED', 'Completed'),
        ('PENDING', 'Pending'),
        ('CANCELLED', 'Cancelled'),
    )

    transaction_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transactions')
    stock = models.CharField(max_length=10,  null=False, blank=False)
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES, null=False, blank=False)
    price_per_share = models.DecimalField(max_digits=18, decimal_places=4, null=False, blank=False)
    num_shares = models.PositiveIntegerField(null=False, blank=False)
    total_amount = models.DecimalField(max_digits=18, decimal_places=4, null=False, blank=False)
    transaction_timestamp = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, choices=TRANSACTION_STATUSES, default='COMPLETED', null=False, blank=False)

    class Meta:
        verbose_name = "Transaction"
        verbose_name_plural = "Transactions"
        ordering = ['-transaction_timestamp']

    def __str__(self):
        return f"{self.transaction_type} {self.num_shares} of {self.stock} by {self.user.name}"