from django.db import models

class Transaction(models.Model):
    """
    Defines the database model for storing transaction data.
    """
    transaction_id = models.CharField(max_length=255, unique=True, db_index=True)
    transaction_type = models.CharField(max_length=50) # Renamed to avoid conflict with Python's 'type'
    user_id = models.IntegerField(max_length=255, db_index=True)
    stock = models.CharField(max_length=100, db_index=True)
    price_per_share = models.DecimalField(max_digits=10, decimal_places=4)
    num_shares = models.IntegerField()
    total_amount = models.DecimalField(max_digits=15, decimal_places=4)
    transaction_timestamp = models.DateTimeField()

    class Meta:
        verbose_name = "Transaction"
        verbose_name_plural = "Transactions"
        ordering = ['-transaction_timestamp'] # Order by newest first

    def __str__(self):
        return f"Transaction {self.transaction_id} by {self.user_id} ({self.transaction_type} {self.stock})"

