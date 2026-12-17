-- BuildAdmin prototype tables (PostgreSQL).
--
-- The tables are loaded from the CSV files that `uv run python -m buildadmin.seed` writes to
-- <data dir>/seed/. Every file has a header row, empty cells are NULL and booleans are
-- true/false, so each table loads with:
--     \copy <table> FROM '<table>.csv' WITH (FORMAT csv, HEADER true)
-- Load in the order of this file (referenced tables first).
--
-- Keys are surrogate hashes: 12 hex characters of a SHA-256 over the natural key (lowercased,
-- spaces collapsed, joined with '|'). The key of a cost row is the bot's bill id, so a row
-- here can be linked to the CSV file the bot writes.
-- is_mock = true marks rows that contain invented values. Delete them when real data is loaded.

CREATE TABLE admins (
    admin_key         char(12) PRIMARY KEY,
    admin_name        text    NOT NULL,
    admin_surname     text    NOT NULL,
    is_active         boolean NOT NULL,
    telegram_username text    NOT NULL,   -- without the @
    telegram_user_id  bigint  UNIQUE,     -- numeric id; this is what the bot checks
    is_mock           boolean NOT NULL DEFAULT false
);

CREATE TABLE apartments (
    apartment_key            char(12) PRIMARY KEY,
    apartment_code           text NOT NULL UNIQUE,   -- Α1 ... ΣΤ2, Greek letters
    owner_name               text NOT NULL,          -- first owner when there are several
    owner_surname            text NOT NULL,
    tenant_name              text,                   -- NULL when the owner is the resident
    tenant_surname           text,
    cost_contribution        integer NOT NULL        -- the apartment's thousandths; all apartments add up to 1000
        CHECK (cost_contribution > 0 AND cost_contribution <= 1000),
    -- closed:           not rented, the owner asked to close the heating (gas); counts half of the
    --                   apartment's cost contribution
    -- empty:            nobody lives there, neither the owner nor a tenant
    -- not_contributing: pays nothing; its costs are shared by the other apartments
    -- rented:           a tenant lives there
    -- resident:         the owner lives there
    apartment_status         text NOT NULL
        CHECK (apartment_status IN ('closed', 'empty', 'not_contributing', 'rented', 'resident')),
    owner_telegram_username  text,
    tenant_telegram_username text,
    is_mock                  boolean NOT NULL DEFAULT false,
    CHECK ((tenant_name IS NULL) = (tenant_surname IS NULL))
);

-- One row per ownership: a person owning an apartment during a period. When the owner changes,
-- the old row stays (is_current_owner = false, owned_until set) and a new row is added.
-- The key is a hash of surname, name, apartment and a period number (1 the first time this person
-- owns this apartment, 2 if they own it again later). It does not change when the flag flips or a
-- date is filled in.
CREATE TABLE owners (
    owner_key         char(12) PRIMARY KEY,
    name              text NOT NULL,
    surname           text NOT NULL,
    related_apartment text NOT NULL REFERENCES apartments (apartment_code),
    -- is_occupant: the owner lives in the apartment during this ownership
    is_occupant       boolean NOT NULL,
    ownership_share   numeric(5,2) NOT NULL CHECK (ownership_share > 0 AND ownership_share <= 100),
    is_current_owner  boolean NOT NULL,
    owned_from        date,                    -- NULL = not known
    owned_until       date,                    -- NULL while the person is a current owner
    telegram_user_id  bigint,
    is_mock           boolean NOT NULL DEFAULT false,
    CHECK (is_current_owner = (owned_until IS NULL)),
    CHECK (owned_from IS NULL OR owned_until IS NULL OR owned_from <= owned_until)
);
-- The same person cannot be a current owner of the same apartment twice
CREATE UNIQUE INDEX owners_one_current_row_per_person
    ON owners (surname, name, related_apartment) WHERE is_current_owner;

-- One row per tenancy, with the same history rules and key as owners
CREATE TABLE tenants (
    tenant_key        char(12) PRIMARY KEY,
    name              text NOT NULL,
    surname           text NOT NULL,
    related_apartment text NOT NULL REFERENCES apartments (apartment_code),
    is_current_tenant boolean NOT NULL,
    rented_from       date,                    -- NULL = not known
    rented_until      date,                    -- NULL while the tenant lives there
    telegram_user_id  bigint,
    is_mock           boolean NOT NULL DEFAULT false,
    CHECK (is_current_tenant = (rented_until IS NULL)),
    CHECK (rented_from IS NULL OR rented_until IS NULL OR rented_from <= rented_until)
);
-- An apartment has at most one current tenant (the apartments table has room for one)
CREATE UNIQUE INDEX tenants_one_current_per_apartment
    ON tenants (related_apartment) WHERE is_current_tenant;

CREATE TABLE invoice_types (
    invoice_key  char(12) PRIMARY KEY,
    issuer       text,                         -- NULL for "Others"
    invoice_type text NOT NULL UNIQUE,
    bill_type    text NOT NULL                 -- the bot's bill type this maps to
        CHECK (bill_type IN ('electricity', 'water', 'gas', 'petrol', 'maintenance',
                             'insurance', 'cleaning', 'elevator', 'other')),
    is_mock      boolean NOT NULL DEFAULT false
);

CREATE TABLE costs (
    cost_key     char(12) PRIMARY KEY,
    month        char(7) NOT NULL CHECK (month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),   -- YYYY-MM
    issuer       text    NOT NULL,             -- as printed on the bill
    total_amount numeric(12,2) NOT NULL,       -- negative for credit notes
    issued_date  date    NOT NULL,
    invoice_type text    NOT NULL REFERENCES invoice_types (invoice_type),
    is_mock      boolean NOT NULL DEFAULT false,
    -- Who and when: filled in by the bot when the administrator confirms a bill
    source_file  text,                         -- the uploaded file, or 'manual entry'
    recorded_at  timestamptz,
    recorded_by  bigint,                       -- Telegram user id of the administrator
    CHECK (month = to_char(issued_date, 'YYYY-MM'))
);

-- The monthly allocation of the costs to the apartments (no data yet). One row per apartment,
-- month and cost; amount_tenant + amount_owner = cost_amount. Negative amounts are allowed.
CREATE TABLE apartment_costs (
    cost_key       char(12) PRIMARY KEY,
    month          smallint NOT NULL CHECK (month BETWEEN 1 AND 12),
    year           smallint NOT NULL CHECK (year BETWEEN 2000 AND 2100),
    apartment_code text     NOT NULL REFERENCES apartments (apartment_code),
    occupant_name  text,                       -- who lived there in that month, as it was then; NULL for an empty apartment
    cost_name      text     NOT NULL REFERENCES invoice_types (invoice_type),
    cost_amount    numeric(12,2) NOT NULL,
    amount_tenant  numeric(12,2) NOT NULL,
    amount_owner   numeric(12,2) NOT NULL,
    is_mock        boolean NOT NULL DEFAULT false,
    UNIQUE (year, month, apartment_code, cost_name),
    CHECK (amount_tenant + amount_owner = cost_amount)
);
-- The total of one apartment for one month (no data yet)
CREATE TABLE apartment_total_costs (
    total_key         char(12) PRIMARY KEY,
    month             smallint NOT NULL CHECK (month BETWEEN 1 AND 12),
    year              smallint NOT NULL CHECK (year BETWEEN 2000 AND 2100),
    apartment_code    text     NOT NULL REFERENCES apartments (apartment_code),
    occupant_name     text,
    total_cost_amount numeric(12,2) NOT NULL,
    amount_tenant     numeric(12,2) NOT NULL,
    amount_owner      numeric(12,2) NOT NULL,
    is_mock           boolean NOT NULL DEFAULT false,
    UNIQUE (year, month, apartment_code),
    CHECK (amount_tenant + amount_owner = total_cost_amount)
);
CREATE TABLE maintenance_companies (
    company_key      char(12) PRIMARY KEY,
    maintenance_type text NOT NULL,
    name             text,
    phone_1          text,
    phone_2          text,
    is_mock          boolean NOT NULL DEFAULT false
);
