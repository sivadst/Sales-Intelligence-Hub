-- Lock this sale until commit so another payment must see the new balance.
DELIMITER //
CREATE TRIGGER check_payment BEFORE INSERT ON payment_splits
FOR EACH ROW
BEGIN
    DECLARE balance DECIMAL(12,2);
    DECLARE booked DATE;
    SELECT pending_amount, date INTO balance, booked
    FROM customer_sales WHERE sale_id=NEW.sale_id FOR UPDATE;
    IF balance IS NULL OR NEW.amount_paid <= 0 OR NEW.amount_paid > balance THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Invalid sale or payment amount';
    END IF;
    IF NEW.payment_date < booked OR NEW.payment_date > CURRENT_DATE THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Invalid payment date';
    END IF;
END//

-- The locked total already includes every previous split. Add this one once.
CREATE TRIGGER apply_payment AFTER INSERT ON payment_splits
FOR EACH ROW
BEGIN
    UPDATE customer_sales
    SET status = IF(received_amount + NEW.amount_paid = gross_sales, 'Close', 'Open'),
        received_amount = received_amount + NEW.amount_paid
    WHERE sale_id = NEW.sale_id;
END//
DELIMITER ;
