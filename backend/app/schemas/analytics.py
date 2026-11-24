from typing import List, Optional
from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class DashboardKPIs(BaseModel):
    today_revenue: Decimal
    today_orders_count: int
    today_gross_profit: Decimal
    average_order_value: Decimal
    total_products_count: int
    low_stock_alerts_count: int
    total_customers_count: int


class TopSellingProduct(BaseModel):
    product_id: str
    sku: str
    name: str
    units_sold: int
    total_revenue: Decimal
    gross_margin_pct: Decimal


class DailySalesTrend(BaseModel):
    sale_date: str
    revenue: Decimal
    orders_count: int
    gross_profit: Decimal
