DROP TABLE IF EXISTS products;
CREATE TABLE products (
  id    INT PRIMARY KEY,
  price NUMERIC(10,2) CONSTRAINT price_positive CHECK (price > 0),
  stock INT CHECK (stock >= 0),
  CONSTRAINT price_or_stock CHECK (price < 1000000 OR stock = 0)
);

-- 制約が効くか
INSERT INTO products VALUES (1, -1, 0);
INSERT INTO products VALUES (2, 10, -1);

-- メタデータの見え方
\d products

SELECT conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'products'::regclass
ORDER BY conname;

SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'products'
ORDER BY constraint_name;

SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_schema = current_schema()
ORDER BY constraint_name;
