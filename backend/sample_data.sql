-- Starting sample data (tables schema.sql mein hain; setup_db.py chalayein)
-- Dummy Data Insert karein
INSERT INTO customers (name, city) VALUES 
('Rahul Sharma', 'Mumbai'),
('Priya Patel', 'Delhi'),
('Amit Singh', 'Bangalore'),
('Sneha Rao', 'Mumbai'),
('Vikram Mehta', 'Delhi');

INSERT INTO products (name, category, price) VALUES 
('Laptop', 'Electronics', 75000.00),
('Smartphone', 'Electronics', 25000.00),
('Headphones', 'Accessories', 2000.00),
('Office Chair', 'Furniture', 8000.00),
('Monitor', 'Electronics', 15000.00);

INSERT INTO orders (customer_id, product_id, quantity, total_amount, order_date) VALUES 
(1, 1, 1, 75000.00, '2026-10-15'),
(2, 2, 2, 50000.00, '2026-10-20'),
(3, 3, 3, 6000.00, '2026-11-05'),
(1, 5, 1, 15000.00, '2026-11-10'),
(4, 2, 1, 25000.00, '2026-11-15'),
(5, 4, 2, 16000.00, '2026-11-20');
