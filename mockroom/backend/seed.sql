-- The room's sample data, loaded into a fresh in-memory database every time a back-end round's server starts.
-- The same people, products and applications as the front-end round's fake API.
CREATE TABLE users (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  role TEXT NOT NULL CHECK (role IN ('admin', 'agent', 'reviewer')),
  created_at TEXT NOT NULL
);
CREATE TABLE products (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  price REAL NOT NULL,
  category TEXT NOT NULL
);
CREATE TABLE applications (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  policy_type TEXT NOT NULL CHECK (policy_type IN ('home', 'auto', 'life')),
  status TEXT NOT NULL CHECK (status IN ('draft', 'submitted', 'in_review', 'approved', 'rejected')),
  premium INTEGER NOT NULL,
  submitted_at TEXT NOT NULL
);

INSERT INTO users VALUES (1, 'Ava Chen', 'ava@example.com', 'admin', '2026-01-10T09:00:00Z');
INSERT INTO users VALUES (2, 'Liam Patel', 'liam@example.com', 'agent', '2026-02-11T09:00:00Z');
INSERT INTO users VALUES (3, 'Maya Garcia', 'maya@example.com', 'reviewer', '2026-03-12T09:00:00Z');
INSERT INTO users VALUES (4, 'Noah Kim', 'noah@example.com', 'admin', '2026-04-13T09:00:00Z');
INSERT INTO users VALUES (5, 'Zara Nguyen', 'zara@example.com', 'agent', '2026-05-14T09:00:00Z');
INSERT INTO users VALUES (6, 'Ethan Smith', 'ethan@example.com', 'reviewer', '2026-06-15T09:00:00Z');
INSERT INTO users VALUES (7, 'Priya Rossi', 'priya@example.com', 'admin', '2026-07-16T09:00:00Z');
INSERT INTO users VALUES (8, 'Lucas Haddad', 'lucas@example.com', 'agent', '2026-08-17T09:00:00Z');
INSERT INTO users VALUES (9, 'Mei Okafor', 'mei@example.com', 'reviewer', '2026-09-18T09:00:00Z');
INSERT INTO users VALUES (10, 'Omar Silva', 'omar@example.com', 'admin', '2026-01-19T09:00:00Z');
INSERT INTO users VALUES (11, 'Sofia Chen', 'sofia@example.com', 'agent', '2026-02-20T09:00:00Z');
INSERT INTO users VALUES (12, 'Arjun Patel', 'arjun@example.com', 'reviewer', '2026-03-21T09:00:00Z');
INSERT INTO users VALUES (13, 'Chloe Garcia', 'chloe@example.com', 'admin', '2026-04-22T09:00:00Z');
INSERT INTO users VALUES (14, 'Diego Kim', 'diego@example.com', 'agent', '2026-05-23T09:00:00Z');
INSERT INTO users VALUES (15, 'Hana Nguyen', 'hana@example.com', 'reviewer', '2026-06-24T09:00:00Z');
INSERT INTO users VALUES (16, 'Ivan Smith', 'ivan@example.com', 'admin', '2026-07-25T09:00:00Z');
INSERT INTO users VALUES (17, 'Jade Rossi', 'jade@example.com', 'agent', '2026-08-26T09:00:00Z');
INSERT INTO users VALUES (18, 'Kofi Haddad', 'kofi@example.com', 'reviewer', '2026-09-27T09:00:00Z');
INSERT INTO users VALUES (19, 'Lena Okafor', 'lena@example.com', 'admin', '2026-01-10T09:00:00Z');
INSERT INTO users VALUES (20, 'Mateo Silva', 'mateo@example.com', 'agent', '2026-02-11T09:00:00Z');
INSERT INTO users VALUES (21, 'Nina Chen', 'nina@example.com', 'reviewer', '2026-03-12T09:00:00Z');
INSERT INTO users VALUES (22, 'Owen Patel', 'owen@example.com', 'admin', '2026-04-13T09:00:00Z');
INSERT INTO users VALUES (23, 'Rhea Garcia', 'rhea@example.com', 'agent', '2026-05-14T09:00:00Z');
INSERT INTO users VALUES (24, 'Sam Kim', 'sam@example.com', 'reviewer', '2026-06-15T09:00:00Z');
INSERT INTO users VALUES (25, 'Tara Nguyen', 'tara@example.com', 'admin', '2026-07-16T09:00:00Z');
INSERT INTO users VALUES (26, 'Uma Smith', 'uma@example.com', 'agent', '2026-08-17T09:00:00Z');
INSERT INTO users VALUES (27, 'Victor Rossi', 'victor@example.com', 'reviewer', '2026-09-18T09:00:00Z');
INSERT INTO users VALUES (28, 'Wen Haddad', 'wen@example.com', 'admin', '2026-01-19T09:00:00Z');
INSERT INTO users VALUES (29, 'Yara Okafor', 'yara@example.com', 'agent', '2026-02-20T09:00:00Z');
INSERT INTO users VALUES (30, 'Zeke Silva', 'zeke@example.com', 'reviewer', '2026-03-21T09:00:00Z');

INSERT INTO products VALUES (1, 'Product 1', 9.99, 'home');
INSERT INTO products VALUES (2, 'Product 2', 46.99, 'auto');
INSERT INTO products VALUES (3, 'Product 3', 83.99, 'life');
INSERT INTO products VALUES (4, 'Product 4', 120.99, 'travel');
INSERT INTO products VALUES (5, 'Product 5', 157.99, 'home');
INSERT INTO products VALUES (6, 'Product 6', 194.99, 'auto');
INSERT INTO products VALUES (7, 'Product 7', 31.99, 'life');
INSERT INTO products VALUES (8, 'Product 8', 68.99, 'travel');
INSERT INTO products VALUES (9, 'Product 9', 105.99, 'home');
INSERT INTO products VALUES (10, 'Product 10', 142.99, 'auto');
INSERT INTO products VALUES (11, 'Product 11', 179.99, 'life');
INSERT INTO products VALUES (12, 'Product 12', 16.99, 'travel');
INSERT INTO products VALUES (13, 'Product 13', 53.99, 'home');
INSERT INTO products VALUES (14, 'Product 14', 90.99, 'auto');
INSERT INTO products VALUES (15, 'Product 15', 127.99, 'life');
INSERT INTO products VALUES (16, 'Product 16', 164.99, 'travel');
INSERT INTO products VALUES (17, 'Product 17', 201.99, 'home');
INSERT INTO products VALUES (18, 'Product 18', 38.99, 'auto');
INSERT INTO products VALUES (19, 'Product 19', 75.99, 'life');
INSERT INTO products VALUES (20, 'Product 20', 112.99, 'travel');
INSERT INTO products VALUES (21, 'Product 21', 149.99, 'home');
INSERT INTO products VALUES (22, 'Product 22', 186.99, 'auto');
INSERT INTO products VALUES (23, 'Product 23', 23.99, 'life');
INSERT INTO products VALUES (24, 'Product 24', 60.99, 'travel');
INSERT INTO products VALUES (25, 'Product 25', 97.99, 'home');
INSERT INTO products VALUES (26, 'Product 26', 134.99, 'auto');
INSERT INTO products VALUES (27, 'Product 27', 171.99, 'life');
INSERT INTO products VALUES (28, 'Product 28', 208.99, 'travel');
INSERT INTO products VALUES (29, 'Product 29', 45.99, 'home');
INSERT INTO products VALUES (30, 'Product 30', 82.99, 'auto');
INSERT INTO products VALUES (31, 'Product 31', 119.99, 'life');
INSERT INTO products VALUES (32, 'Product 32', 156.99, 'travel');
INSERT INTO products VALUES (33, 'Product 33', 193.99, 'home');
INSERT INTO products VALUES (34, 'Product 34', 30.99, 'auto');
INSERT INTO products VALUES (35, 'Product 35', 67.99, 'life');
INSERT INTO products VALUES (36, 'Product 36', 104.99, 'travel');
INSERT INTO products VALUES (37, 'Product 37', 141.99, 'home');
INSERT INTO products VALUES (38, 'Product 38', 178.99, 'auto');
INSERT INTO products VALUES (39, 'Product 39', 15.99, 'life');
INSERT INTO products VALUES (40, 'Product 40', 52.99, 'travel');
INSERT INTO products VALUES (41, 'Product 41', 89.99, 'home');
INSERT INTO products VALUES (42, 'Product 42', 126.99, 'auto');
INSERT INTO products VALUES (43, 'Product 43', 163.99, 'life');
INSERT INTO products VALUES (44, 'Product 44', 200.99, 'travel');
INSERT INTO products VALUES (45, 'Product 45', 37.99, 'home');
INSERT INTO products VALUES (46, 'Product 46', 74.99, 'auto');
INSERT INTO products VALUES (47, 'Product 47', 111.99, 'life');
INSERT INTO products VALUES (48, 'Product 48', 148.99, 'travel');
INSERT INTO products VALUES (49, 'Product 49', 185.99, 'home');
INSERT INTO products VALUES (50, 'Product 50', 22.99, 'auto');

INSERT INTO applications VALUES (1000, 1, 'home', 'draft', 400, '2026-10-01T00:00:00.000Z');
INSERT INTO applications VALUES (1001, 2, 'auto', 'in_review', 453, '2026-10-02T00:00:00.000Z');
INSERT INTO applications VALUES (1002, 3, 'life', 'rejected', 506, '2026-10-03T00:00:00.000Z');
INSERT INTO applications VALUES (1003, 4, 'home', 'submitted', 559, '2026-10-04T00:00:00.000Z');
INSERT INTO applications VALUES (1004, 5, 'auto', 'approved', 612, '2026-10-05T00:00:00.000Z');
INSERT INTO applications VALUES (1005, 6, 'life', 'draft', 665, '2026-10-06T00:00:00.000Z');
INSERT INTO applications VALUES (1006, 7, 'home', 'in_review', 718, '2026-10-07T00:00:00.000Z');
INSERT INTO applications VALUES (1007, 8, 'auto', 'rejected', 771, '2026-10-08T00:00:00.000Z');
INSERT INTO applications VALUES (1008, 9, 'life', 'submitted', 824, '2026-10-09T00:00:00.000Z');
INSERT INTO applications VALUES (1009, 10, 'home', 'approved', 877, '2026-10-10T00:00:00.000Z');
INSERT INTO applications VALUES (1010, 11, 'auto', 'draft', 930, '2026-10-11T00:00:00.000Z');
INSERT INTO applications VALUES (1011, 12, 'life', 'in_review', 983, '2026-10-12T00:00:00.000Z');
INSERT INTO applications VALUES (1012, 13, 'home', 'rejected', 1036, '2026-10-13T00:00:00.000Z');
INSERT INTO applications VALUES (1013, 14, 'auto', 'submitted', 1089, '2026-10-14T00:00:00.000Z');
INSERT INTO applications VALUES (1014, 15, 'life', 'approved', 1142, '2026-10-15T00:00:00.000Z');
INSERT INTO applications VALUES (1015, 16, 'home', 'draft', 1195, '2026-10-16T00:00:00.000Z');
INSERT INTO applications VALUES (1016, 17, 'auto', 'in_review', 1248, '2026-10-17T00:00:00.000Z');
INSERT INTO applications VALUES (1017, 18, 'life', 'rejected', 401, '2026-10-18T00:00:00.000Z');
INSERT INTO applications VALUES (1018, 19, 'home', 'submitted', 454, '2026-10-19T00:00:00.000Z');
INSERT INTO applications VALUES (1019, 20, 'auto', 'approved', 507, '2026-10-20T00:00:00.000Z');
INSERT INTO applications VALUES (1020, 21, 'life', 'draft', 560, '2026-10-21T00:00:00.000Z');
INSERT INTO applications VALUES (1021, 22, 'home', 'in_review', 613, '2026-10-22T00:00:00.000Z');
INSERT INTO applications VALUES (1022, 23, 'auto', 'rejected', 666, '2026-10-23T00:00:00.000Z');
INSERT INTO applications VALUES (1023, 24, 'life', 'submitted', 719, '2026-10-24T00:00:00.000Z');
INSERT INTO applications VALUES (1024, 25, 'home', 'approved', 772, '2026-10-25T00:00:00.000Z');
