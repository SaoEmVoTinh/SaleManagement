from typing import List, Dict, Any
from datetime import datetime, date, timezone, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_
from app.models.sales import SalesOrder, SalesOrderItem, OrderStatus
from app.models.inventory import Product, Inventory
from app.models.crm import Customer
from app.schemas.analytics import DashboardKPIs, TopSellingProduct, DailySalesTrend


class CRUDAnalytics:
    def get_dashboard_kpis(self, db: Session) -> DashboardKPIs:
        # Today's date range in UTC
        now = datetime.now(timezone.utc)
        today_start = datetime(now.year, now.month, now.day, 0, 0, 0, tzinfo=timezone.utc)

        # 1. Today's Completed Orders
        stmt_today_orders = select(SalesOrder).where(
            SalesOrder.created_at >= today_start,
            SalesOrder.status == OrderStatus.COMPLETED
        )
        today_orders = list(db.scalars(stmt_today_orders).all())

        today_revenue = sum((o.total_amount for o in today_orders), Decimal("0.00"))
        today_orders_count = len(today_orders)
        avg_order_value = (
            (today_revenue / today_orders_count) if today_orders_count > 0 else Decimal("0.00")
        )

        # 2. Today's Gross Profit (sum of (unit_price - unit_cost) * qty for today's order items)
        today_gross_profit = Decimal("0.00")
        for order in today_orders:
            for item in order.items:
                profit_per_unit = item.unit_price - item.unit_cost
                today_gross_profit += profit_per_unit * item.quantity

        # 3. Product Count
        total_products_count = db.scalar(
            select(func.count(Product.id)).where(Product.is_deleted == False)
        ) or 0

        # 4. Low Stock Alerts Count
        low_stock_count = db.scalar(
            select(func.count(Inventory.id)).where(
                Inventory.quantity_on_hand <= Inventory.reorder_point
            )
        ) or 0

        # 5. Customer Count
        total_customers_count = db.scalar(
            select(func.count(Customer.id)).where(Customer.is_deleted == False)
        ) or 0

        return DashboardKPIs(
            today_revenue=today_revenue,
            today_orders_count=today_orders_count,
            today_gross_profit=today_gross_profit,
            average_order_value=round(avg_order_value, 2),
            total_products_count=total_products_count,
            low_stock_alerts_count=low_stock_count,
            total_customers_count=total_customers_count
        )

    def get_top_selling_products(
        self, db: Session, *, limit: int = 10
    ) -> List[TopSellingProduct]:
        """Aggregate top selling products by units sold."""
        stmt = (
            select(
                Product.id,
                Product.sku,
                Product.name,
                func.sum(SalesOrderItem.quantity).label("units_sold"),
                func.sum(SalesOrderItem.subtotal).label("total_revenue"),
                func.sum(SalesOrderItem.unit_cost * SalesOrderItem.quantity).label("total_cost")
            )
            .join(SalesOrderItem, SalesOrderItem.product_id == Product.id)
            .join(SalesOrder, SalesOrder.id == SalesOrderItem.order_id)
            .where(SalesOrder.status == OrderStatus.COMPLETED)
            .group_by(Product.id, Product.sku, Product.name)
            .order_by(func.sum(SalesOrderItem.quantity).desc())
            .limit(limit)
        )

        results = db.execute(stmt).all()
        top_products = []
        for r in results:
            revenue = r.total_revenue or Decimal("0.00")
            cost = r.total_cost or Decimal("0.00")
            margin = ((revenue - cost) / revenue * 100) if revenue > 0 else Decimal("0.00")

            top_products.append(
                TopSellingProduct(
                    product_id=str(r.id),
                    sku=r.sku,
                    name=r.name,
                    units_sold=int(r.units_sold or 0),
                    total_revenue=revenue,
                    gross_margin_pct=round(margin, 2)
                )
            )
        return top_products


crud_analytics = CRUDAnalytics()
