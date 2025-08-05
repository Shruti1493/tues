# # transactions_app/serializers.py
# from rest_framework import serializers
# from .models import Transaction

# class TransactionSerializer(serializers.ModelSerializer):
#     """
#     Serializer for the Transaction model.
#     Handles validation and deserialization of incoming JSON data
#     into Transaction model instances.
#     """
#     # Custom field name mapping for TRANSACTION_TYPES to transaction_type
#     TRANSACTION_TYPES = serializers.CharField(source='transaction_type')

#     class Meta:
#         model = Transaction
#         fields = [
#             'transaction_id',
#             'TRANSACTION_TYPES', # Use the custom field name here
#             'user_id',
#             'stock',
#             'price_per_share',
#             'num_shares',
#             'total_amount',
#             'transaction_timestamp'
#         ]
#         # Ensure transaction_id is unique
#         extra_kwargs = {
#             'transaction_id': {'validators': []}, # Clear default unique validator if needed for custom handling
#         }

#     def validate_transaction_id(self, value):
#         """
#         Custom validation for transaction_id to ensure uniqueness.
#         This handles the IntegrityError more gracefully than relying solely on the database.
#         """
#         if Transaction.objects.filter(transaction_id=value).exists():
#             raise serializers.ValidationError("Transaction ID already exists.")
#         return value

#     def create(self, validated_data):
#         """
#         Create and return a new `Transaction` instance, given the validated data.
#         """
#         # The source='transaction_type' in TRANSACTION_TYPES handles the mapping
#         return Transaction.objects.create(**validated_data)

# transactions_app/serializers.py
from rest_framework import serializers
from .models import Transaction
from datetime import timedelta
from django.utils import timezone

# Re-include the existing TransactionSerializer
class TransactionSerializer(serializers.ModelSerializer):
    """
    Serializer for the Transaction model.
    Handles validation and deserialization of incoming JSON data
    into Transaction model instances.
    """
    TRANSACTION_TYPES = serializers.CharField(source='transaction_type')

    class Meta:
        model = Transaction
        fields = [
            'transaction_id',
            'TRANSACTION_TYPES',
            'user_id',
            'stock',
            'price_per_share',
            'num_shares',
            'total_amount',
            'transaction_timestamp'
        ]
        extra_kwargs = {
            'transaction_id': {'validators': []},
        }

    def validate_transaction_id(self, value):
        if Transaction.objects.filter(transaction_id=value).exists():
            raise serializers.ValidationError("Transaction ID already exists.")
        return value

    def create(self, validated_data):
        return Transaction.objects.create(**validated_data)


# New Serializer for Portfolio Data
class StockPortfolioSerializer(serializers.Serializer):
    """
    Serializer for individual stock portfolio data.
    """
    stock = serializers.CharField(max_length=100)
    current_shares = serializers.IntegerField()
    average_cost = serializers.DecimalField(max_digits=15, decimal_places=4)
    short_term_shares = serializers.IntegerField()
    long_term_shares = serializers.IntegerField()
    # You can add more fields here like total_value, unrealized_gain_loss etc.


class UserPortfolioSerializer(serializers.Serializer):
    """
    Serializer for a user's complete portfolio.
    """
    user_id = serializers.CharField(max_length=255)
    portfolio = StockPortfolioSerializer(many=True) # A list of stock portfolios
    # You could add overall portfolio summary fields here if needed
