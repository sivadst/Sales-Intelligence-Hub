CREATE TABLE branches (
    branch_id INT AUTO_INCREMENT PRIMARY KEY,
    branch_name VARCHAR(100) NOT NULL UNIQUE,
    branch_admin_name VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    branch_id INT,
    role ENUM('Super Admin','Admin') NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    CONSTRAINT user_branch FOREIGN KEY (branch_id) REFERENCES branches(branch_id),
    CONSTRAINT role_scope CHECK (
        (role='Super Admin' AND branch_id IS NULL) OR
        (role='Admin' AND branch_id IS NOT NULL)
    ),
    CONSTRAINT hashed_password CHECK (password LIKE '$argon2id$%')
) ENGINE=InnoDB;

CREATE TABLE customer_sales (
    sale_id INT AUTO_INCREMENT PRIMARY KEY,
    branch_id INT NOT NULL,
    date DATE NOT NULL,
    name VARCHAR(100) NOT NULL,
    mobile_number VARCHAR(15) NOT NULL UNIQUE,
    product_name VARCHAR(30) NOT NULL,
    gross_sales DECIMAL(12,2) NOT NULL,
    received_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
    pending_amount DECIMAL(12,2) GENERATED ALWAYS AS
        (gross_sales - received_amount) STORED,
    status ENUM('Open','Close') NOT NULL DEFAULT 'Open',
    CONSTRAINT sale_branch FOREIGN KEY (branch_id) REFERENCES branches(branch_id),
    CONSTRAINT valid_mobile CHECK (mobile_number REGEXP '^[6-9][0-9]{9}$'),
    CONSTRAINT positive_gross CHECK (gross_sales > 0),
    CONSTRAINT valid_received CHECK (received_amount BETWEEN 0 AND gross_sales),
    CONSTRAINT valid_status CHECK (
        (status='Close' AND received_amount=gross_sales) OR
        (status='Open' AND received_amount<gross_sales)
    ),
    INDEX branch_period (branch_id, date),
    INDEX sales_period (date)
) ENGINE=InnoDB;

CREATE TABLE payment_splits (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    sale_id INT NOT NULL,
    payment_date DATE NOT NULL,
    amount_paid DECIMAL(12,2) NOT NULL,
    payment_method VARCHAR(50) NOT NULL,
    request_id CHAR(36) UNIQUE,
    CONSTRAINT split_sale FOREIGN KEY (sale_id) REFERENCES customer_sales(sale_id),
    CONSTRAINT positive_split CHECK (amount_paid > 0),
    CONSTRAINT valid_method CHECK (payment_method IN ('Cash','UPI','Card')),
    INDEX sale_history (sale_id, payment_date)
) ENGINE=InnoDB;
