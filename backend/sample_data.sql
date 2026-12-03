-- Tables create karein
CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    city VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    category VARCHAR(50),
    price NUMERIC(10, 2)
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(id),
    product_id INT REFERENCES products(id),
    quantity INT,
    total_amount NUMERIC(10, 2),
    order_date DATE
);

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