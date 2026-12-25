def quote_cents(unit_price, quantity):
    return unit_price * quantity + (500 if quantity < 3 else 0)
