# trading_app_project_backend/orders/serializers.py
from rest_framework import serializers
from .models import Transaction # Import the Transaction model

class OrderSerializer(serializers.Serializer):
    ticker = serializers.CharField(max_length=10)
    price = serializers.DecimalField(max_digits=18, decimal_places=4)
    num_shares = serializers.IntegerField(min_value=1)

    def validate(self, data):
        if data['price'] <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        if data['num_shares'] <= 0:
            raise serializers.ValidationError("Number of shares must be greater than zero.")
        return data

class TransactionSerializer(serializers.ModelSerializer): # Changed to ModelSerializer
    ticker = serializers.CharField( read_only=True) # Get ticker from related Stock
    companyName = serializers.CharField( read_only=True) # Get company name from related Stock

    class Meta:
        model = Transaction
        fields = [
            'transaction_id', 'ticker', 'companyName', 'transaction_type',
            'price_per_share', 'num_shares', 'total_amount', 'transaction_timestamp', 'status'
        ]
        read_only_fields = [
            'transaction_id', 'ticker', 'companyName', 'transaction_type',
            'price_per_share', 'num_shares', 'total_amount', 'transaction_timestamp', 'status'
        ]