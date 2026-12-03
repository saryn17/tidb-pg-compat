DROP TABLE IF EXISTS tasks;
DROP TYPE IF EXISTS priority;
CREATE TYPE priority AS ENUM ('low', 'medium', 'high');
CREATE TABLE tasks (id INT PRIMARY KEY, p priority);
INSERT INTO tasks VALUES (1, 'high'), (2, 'low'), (3, 'medium');

SELECT * FROM tasks ORDER BY p;
SELECT * FROM tasks WHERE p > 'low' ORDER BY id;
SELECT MIN(p), MAX(p) FROM tasks;
