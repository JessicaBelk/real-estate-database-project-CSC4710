# Real Estate Database

This PostgreSQL project follows the real estate ERD and relational schema.
It defines offices, agents, clients, properties, ownership, property features,
listings, showings, offers, and sales in `schema.sql`.

The database has primary and foreign keys, composite keys, and constraints for
the relationships in the ERD. `property_feature` stores the multivalued
feature attribute. An agent's years of service is derived from `hire_date`,
not stored as a separate column.

## Shared server

PostgreSQL is the database server. pgAdmin 4 and SQL Shell (`psql`) are two
different clients that can connect to it. Installing pgAdmin on each computer
does not create a shared server or synchronize two local databases.

You and your partner need access to the **same hosted PostgreSQL server and
database**. Ask the server administrator or hosting provider for the host,
port, database name, individual usernames, passwords, and SSL requirements.
The host must allow connections from both of your computers, and your roles
must have the appropriate database and table permissions. Do not commit
passwords or connection strings containing passwords to this repository.
This repository does not provision or configure a hosted server.

## Create the database and tables

The schema is intended for a **new, empty database**. Run it only once on the
shared database, not once per person. It creates all tables in one transaction
and does not migrate an existing schema or replace existing tables. The server
administrator may need to create the database and grant schema permissions.

### Using pgAdmin 4

1. Register the server in pgAdmin: under Servers, choose **Register > Server**.
   Enter a name, then enter the supplied host, port, maintenance database
   (often `postgres`), username, and password on the Connection tab. Configure
   SSL according to the provider's instructions. In current pgAdmin versions,
   add `SSL mode` = `require` under the Parameters tab.
2. If a database has not already been provided, create `real_estate_db` under
   Databases, provided your role has permission.
3. Select that database, open **Tools > Query Tool**, and open `schema.sql`
   from this project. Execute the script with the Execute button.
4. Refresh the database's schemas and tables in the browser. Confirm that all
   ten tables were created.

### Using SQL Shell (psql)

1. Open SQL Shell and enter the supplied host, database name, port, username,
   and password at its prompts. Use the provider's SSL connection instructions
   if required.
2. If an administrator needs to create the database, connect to a maintenance
   database such as `postgres`, run `CREATE DATABASE real_estate_db;`, and then
   run `\connect real_estate_db`. Skip creation if the database already exists.
3. If the schema has not already been installed, run the following command,
   replacing the example with the full path to your copy of `schema.sql`:

   ```text
   \i 'C:\\path\\to\\schema.sql'
   ```

4. Run `\dt` to list the tables. Both clients should connect to the same host
   and database to see the same data.

`data.sql` supplies fictional demonstration records, separate from the real
RentCast staging data. Review it before running it: it requires all ten ERD
tables to be empty and inserts the records in one transaction. Do not present
the demo people, properties, ownership, or transactions as real. The script
does not touch the RentCast staging tables or request ledger.

`presentation_queries.sql` contains read-only queries for both the staged
RentCast data and the fictional demonstration records. Label their results
accordingly. Database changes are stored on the server, not in Git. Git shares
the SQL files, but changes must be applied to the database separately.

## RentCast import and request safeguards

The optional importer stages RentCast sale listings separately in the
`api_import` schema. It does **not** create fake owners or insert anything
into the ERD's `property`, `owns`, or `listing` tables. Records must be
reviewed and ownership verified before a separate, intentional transfer.
The source ID identifies a property, so a later result for the same property
replaces its staged snapshot. Check RentCast's terms and the course privacy
requirements before importing, retaining, or sharing real property data.

The importer has a shared **lifetime budget of 10 attempted requests**, not
10 per person or per billing period. It reserves a slot in the shared database
before contacting RentCast, even if a request fails, times out, or the program
closes. Concurrent users of this importer share that limit. There are no
automatic retries or pagination, and each request returns at most 100 records.
Every request requires typing `FETCH`. There is deliberately no reset command.

**This is not a provider-side spending cap.** RentCast charges for successful
requests beyond its included allowance and does not provide an automatic hard
cap. Requests made in RentCast's playground, other scripts, or another database
are not counted here. Both partners must use the same shared database and this
importer, check the RentCast dashboard before each run, and stop if account
usage approaches 50. Never delete or recreate the request ledger to reset it.
If the budget is exhausted, review account usage and agree on a plan before
changing the code. A 200 response may be billed even if staging fails.

### One-time setup

1. Sign up for RentCast's Developer API plan and verify the current terms and
   overage charges before activating it. Create an API key privately.
2. The `api_import` schema has already been installed on the current shared
   Neon database. For a different, new database, run `api_setup.sql` once in
   that database. Do not rerun it on the existing shared database: it contains
   the request ledger. The importer fails closed if setup is missing.
3. Install Python and run `python -m pip install -r requirements.txt`.
4. In a private PowerShell window, set session-only environment variables:

   ```powershell
   $env:DATABASE_URL = Read-Host 'Paste your Neon connection string'
   $env:RENTCAST_API_KEY = Read-Host 'Paste your RentCast API key'
   ```

   Get the SSL-enabled database connection string from Neon. Do not put keys,
   passwords, connection strings, or actual property records in Git or chat.
   Close the PowerShell window when finished. Each partner needs their own
   authorized database credentials with access to `api_import` tables and its
   identity sequence; creating a Neon account alone does not grant those SQL
   permissions. Use a secure channel to provision access.

5. From the project folder, check the shared budget without calling RentCast:

   ```powershell
   python rentcast_import.py --status
   ```

6. Only after checking the RentCast dashboard and both partners' external usage,
   run one request, substituting your chosen ZIP code:

   ```powershell
   python rentcast_import.py --zip 30303 --limit 50
   ```

   Confirm with `FETCH`. View staged results in pgAdmin under
   **Schemas > api_import > Tables > sale_listing_stage**.
   Stop and investigate any error rather than repeatedly retrying.

## Adding properties

The ERD requires every property to have at least one owner. This is checked at
transaction end, so insert a property and its first ownership record in the
same transaction, after creating the client:

```sql
BEGIN;
INSERT INTO client (client_id, first_name, last_name)
VALUES (1, 'Alex', 'Example');
INSERT INTO property (property_id, property_type)
VALUES (1, 'House');
INSERT INTO owns (client_id, property_id, ownership_pct, acquired_date)
VALUES (1, 1, 100, CURRENT_DATE);
COMMIT;
```

Use IDs that do not already exist. Deleting or changing the last ownership
record also requires adding another owner or deleting the property in the same
transaction. Foreign keys still prevent deletion while dependent rows exist.

For example, derive years of service when querying agents:

```sql
SELECT agent_id, first_name, last_name,
       EXTRACT(YEAR FROM age(CURRENT_DATE, hire_date)) AS years_of_service
FROM agent;
```
