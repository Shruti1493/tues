# trading_app_project_backend/trading_app_project/urls.py

from django.contrib import admin
from django.urls import path, include # Make sure 'include' is imported

urlpatterns = [
    path('admin/', admin.site.urls),

    path('market/', include('market.urls')), 
    path('auth/', include('account.urls')),
    path('api/orders/', include('orders.urls')),   
    path('api/', include('portfolio.urls')),

]