# Jewellery Shop Management System

**HTML + CSS + JavaScript · Flask · MySQL**

A local browser app for the database course project. It supports a first-run administrator, a searchable jewellery catalogue, customers, orders, and stock changes. No C#, SQLite, invoices, online payments, cloud deployment, or example credentials are needed.

## One-time Windows setup

1. Install **Python 3.11 or newer** and **MySQL Community Server 8.4**. MySQL Workbench is optional: it is a client, not the server. See [Python downloads](https://www.python.org/downloads/) and [MySQL Community Server downloads](https://dev.mysql.com/downloads/mysql/).
2. Connect to the MySQL server as its administrator. In MySQL Workbench, open and execute the **whole** `sql/setup.sql` file. It creates the `jewellery_shop` schema, tables and view. Run `sql/demo-data.sql` next if you want fictional sample products and customers.
3. In a Workbench SQL tab, create a separate local app account. Replace the example password with your own before running this block. Use the same local connection host in both the account and your configuration.

   ```sql
   CREATE USER 'jewellery_app'@'localhost' IDENTIFIED BY 'CHANGE_TO_YOUR_OWN_PASSWORD';
   GRANT SELECT, INSERT, UPDATE ON jewellery_shop.* TO 'jewellery_app'@'localhost';
   ```

4. Copy `.env.example` to `.env`. Put your **MySQL account password** on the `DB_PASSWORD` line. Typical local settings are host `127.0.0.1` and port `3306`. If your password includes a space or a hash, quote the value. Do not share the `.env` file. The MySQL password is separate from the account you will create in the browser.
5. Double-click **Run_Jewellery_Shop.bat**. It uses an isolated Python environment and opens [http://127.0.0.1:5000/](http://127.0.0.1:5000/). Leave the terminal open during the demo. On first launch, create an application administrator with a password of at least 8 characters.

If your MySQL server is already installed, start with step 2. If port 5000 is busy, change `APP_PORT` in `.env`.

### Run manually in VS Code

Open a terminal in the extracted project folder, then run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open the loopback address printed in the terminal. On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python` instead. The launcher is for local coursework, not public production deployment.

## Rehearse the demo

Follow **Flask_MySQL_Demo_Guide.pdf** for the walkthrough, expected result and code explanation.

- `templates/`: HTML/Jinja pages, including the dashboard and forms.
- `static/style.css`: responsive layout and colour system.
- `static/app.js`: adding line inputs and updating the estimate; Flask still checks every submitted value.
- `app.py`: URLs, sign-in, input checks, and business logic.
- `db.py`: reusable MySQL connection, bound parameters, and commit/rollback.
- `sql/setup.sql`: five tables, constraints, and the order-total view.
- `sql/example-queries.sql`: queries for the viva.

## Troubleshooting

- **Access denied:** Check the local MySQL username, password, and granted permissions. A MySQL Workbench connection using a different user does not update the app.
- **Unknown database or table:** Run every statement in `sql/setup.sql` as a MySQL administrator.
- **Connection refused:** Start the MySQL service and confirm `DB_PORT`. Workbench alone does not start a server.
- **Lost application password:** Preserve the database and ask the database administrator to help reset the local demo account. There is no built-in backdoor or default password.

## Optional integration tests

`tests/test_integration.py` intentionally creates a separate `jewellery_shop_test` database. It refuses to run if that schema already exists and never deletes it. Set `TEST_MYSQL_HOST`, `TEST_MYSQL_PORT`, `TEST_MYSQL_USER` and `TEST_MYSQL_PASSWORD` for a disposable test server with permission to create that schema, then run the test script with `PYTHONPATH` pointing to the project folder. Do not use a production server. The app's runtime account does not need schema-creation privileges.

## Verification included

The integration suite ran against MySQL Community Server 8.4.13. A separate Chromium run used the limited MySQL app account and verified first login, adding inventory, the JavaScript order controls, saving and cancelling an order, and a 390-pixel mobile viewport. See `docs/Test_Results.txt` and the screenshots. The Windows batch file is supplied for convenience; the app itself was exercised in a Linux test environment.

## SQL reference files

- `sql/Aster_Jewellery_Database_Setup.sql`: standalone MySQL schema creation script.
- `sql/Aster_Jewellery_Application_Queries.sql`: documented SQL queries used by the app.
