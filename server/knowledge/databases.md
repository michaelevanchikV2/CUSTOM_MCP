# Company databases (example knowledge document)

Replace this file with real, non-secret facts. Never put passwords, tokens, or customer personal data here.

- Example: the `sales` database holds orders, order lines and invoices. Prefer the `v_orders` view over the raw `orders` table; cancelled orders are already removed there.
- Example: the `crm` database holds customers and contacts. `customer.status = 3` means closed.
- Example: the `warehouse` database is a nightly copy; it is one day behind.
