import sqlite3
import random
from datetime import date, timedelta
from contextlib import closing

from database import DB_PATH, create_database


def seed_database():
    create_database()

    # Fixed seed ensures reproducible data for evaluation.
    random.seed(42)

    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        with conn:
            # Reset synthetic data in foreign key dependency order.
            for table in ("order_items", "orders", "products", "customers"):
                conn.execute(f"DELETE FROM {table}")

            countries = ["Denmark", "Germany", "Sweden", "Norway", "France"]

            customers = [
                (
                    i,
                    f"Customer {i}",
                    f"customer{i}@example.com",
                    random.choice(countries)
                )
                for i in range(1, 101)
            ]

            conn.executemany(
                "INSERT INTO customers VALUES (?, ?, ?, ?)",
                customers
            )

            categories = [
                "Electronics",
                "Clothing",
                "Sports",
                "Home",
                "Accessories"
            ]

            products = [
                (
                    i,
                    f"Product {i}",
                    categories[(i - 1) % len(categories)],
                    round(random.uniform(10, 500), 2)
                )
                for i in range(1, 51)
            ]

            conn.executemany(
                "INSERT INTO products VALUES (?, ?, ?, ?)",
                products
            )

            orders = []
            order_items = []

            start_date = date(2026, 1, 1)
            statuses = ["completed", "pending", "cancelled"]

            product_prices = {
                product[0]: product[3] for product in products
            }

            for order_id in range(1, 1001):
                order_date = start_date + timedelta(
                    days=random.randint(0, 334)
                )

                orders.append((
                    order_id,
                    random.randint(1, 90),
                    order_date.isoformat(),
                    random.choices(
                        statuses, weights=[80, 10, 10]
                    )[0]
                ))

                # Each order contains between 1 and 5 distinct products.
                product_ids = random.sample(
                    range(1, 51),
                    random.randint(1, 5)
                )

                for product_id in product_ids:
                    order_items.append((
                        order_id,
                        product_id,
                        random.randint(1, 5),
                        product_prices[product_id]
                    ))

            conn.executemany(
                "INSERT INTO orders VALUES (?, ?, ?, ?)",
                orders
            )

            conn.executemany("""
                INSERT INTO order_items
                (order_id, product_id, quantity, unit_price)
                VALUES (?, ?, ?, ?)
            """, order_items)

    print("Database seeded successfully.")
    print(f"Customers: {len(customers)}")
    print(f"Products: {len(products)}")
    print(f"Orders: {len(orders)}")
    print(f"Order items: {len(order_items)}")


if __name__ == "__main__":
    seed_database()