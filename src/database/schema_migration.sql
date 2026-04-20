-- ============================================================
-- src/database/schema_migration.sql
--
-- Checkout Microservice — Production Database Schema Migration
-- Version: 2.0.0
-- Description: Drop and recreate user-related tables to support
--              the new authentication and payment tracking schema.
--
-- !! WARNING: DESTRUCTIVE MIGRATION — PRODUCTION DATA WILL BE LOST !!
-- !! Always take a full database backup before running this script. !!
-- !! Run in a transaction and verify row counts before committing.  !!
--
-- Author:  DevOps Team
-- Date:    2024-01-15
-- Ticket:  JIRA-1042 — Refactor user schema for PCI-DSS Compliance
-- ============================================================

BEGIN;

-- ============================================================
-- STEP 1: Drop Existing Tables (DESTRUCTIVE — DATA LOSS RISK)
-- ============================================================

-- Drop dependent tables first to avoid foreign key constraint errors

DROP TABLE IF EXISTS payment_transactions CASCADE;
DROP TABLE IF EXISTS refresh_tokens CASCADE;
DROP TABLE IF EXISTS user_sessions CASCADE;
DROP TABLE IF EXISTS user_roles CASCADE;
DROP TABLE IF EXISTS users CASCADE;

-- Also drop any associated types and enums
DROP TYPE IF EXISTS user_status_enum CASCADE;
DROP TYPE IF EXISTS payment_status_enum CASCADE;
DROP TYPE IF EXISTS token_type_enum CASCADE;

-- ============================================================
-- STEP 2: Create Custom Enum Types
-- ============================================================

CREATE TYPE user_status_enum AS ENUM (
    'active',
    'inactive',
    'suspended',
    'pending_verification',
    'deleted'
);

CREATE TYPE payment_status_enum AS ENUM (
    'pending',
    'processing',
    'succeeded',
    'failed',
    'refunded',
    'partially_refunded',
    'cancelled',
    'disputed'
);

CREATE TYPE token_type_enum AS ENUM (
    'access',
    'refresh',
    'password_reset',
    'email_verification'
);

-- ============================================================
-- STEP 3: Recreate the `users` Table
-- ============================================================

CREATE TABLE users (
    id                      UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    email                   VARCHAR(320)    NOT NULL,
    email_verified          BOOLEAN         NOT NULL DEFAULT FALSE,
    email_verification_token VARCHAR(128)   NULL,
    password_hash           TEXT            NOT NULL,
    first_name              VARCHAR(100)    NOT NULL,
    last_name               VARCHAR(100)    NOT NULL,
    phone_number            VARCHAR(30)     NULL,
    status                  user_status_enum NOT NULL DEFAULT 'pending_verification',
    stripe_customer_id      VARCHAR(64)     NULL,          -- Stripe Customer object ID
    default_payment_method  VARCHAR(128)    NULL,          -- Stripe PaymentMethod ID
    billing_address_line1   VARCHAR(255)    NULL,
    billing_address_line2   VARCHAR(255)    NULL,
    billing_city            VARCHAR(100)    NULL,
    billing_state           VARCHAR(100)    NULL,
    billing_zip             VARCHAR(20)     NULL,
    billing_country         CHAR(2)         NULL,          -- ISO 3166-1 alpha-2
    created_at              TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    last_login_at           TIMESTAMPTZ     NULL,
    deleted_at              TIMESTAMPTZ     NULL,          -- Soft-delete timestamp

    CONSTRAINT users_email_unique UNIQUE (email),
    CONSTRAINT users_email_format CHECK (email ~* '^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$'),
    CONSTRAINT users_phone_format CHECK (phone_number ~* '^\+?[0-9\s\-\(\)]{7,20}$' OR phone_number IS NULL)
);

-- Indexes for common query patterns
CREATE INDEX idx_users_email         ON users (email);
CREATE INDEX idx_users_status        ON users (status);
CREATE INDEX idx_users_stripe_id     ON users (stripe_customer_id);
CREATE INDEX idx_users_created_at    ON users (created_at DESC);
CREATE INDEX idx_users_deleted_at    ON users (deleted_at) WHERE deleted_at IS NOT NULL;

-- Trigger: auto-update `updated_at` on row modification
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================
-- STEP 4: Recreate the `user_roles` Table
-- ============================================================

CREATE TABLE user_roles (
    id         SERIAL          PRIMARY KEY,
    user_id    UUID            NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role       VARCHAR(50)     NOT NULL,
    granted_at TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    granted_by UUID            NULL REFERENCES users(id) ON DELETE SET NULL,

    CONSTRAINT user_roles_unique UNIQUE (user_id, role),
    CONSTRAINT user_roles_valid  CHECK (role IN ('admin', 'manager', 'user', 'readonly', 'service_account'))
);

CREATE INDEX idx_user_roles_user_id ON user_roles (user_id);

-- ============================================================
-- STEP 5: Recreate the `user_sessions` Table
-- ============================================================

CREATE TABLE user_sessions (
    id          UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID            NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    ip_address  INET            NOT NULL,
    user_agent  TEXT            NULL,
    country     CHAR(2)         NULL,
    is_active   BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    expires_at  TIMESTAMPTZ     NOT NULL,
    revoked_at  TIMESTAMPTZ     NULL
);

CREATE INDEX idx_sessions_user_id   ON user_sessions (user_id);
CREATE INDEX idx_sessions_active    ON user_sessions (user_id, is_active) WHERE is_active = TRUE;
CREATE INDEX idx_sessions_expires   ON user_sessions (expires_at);

-- ============================================================
-- STEP 6: Recreate the `refresh_tokens` Table
-- ============================================================

CREATE TABLE refresh_tokens (
    id           UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID            NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id   UUID            NULL REFERENCES user_sessions(id) ON DELETE SET NULL,
    token_hash   VARCHAR(128)    NOT NULL,     -- SHA-256 hash of the raw token
    type         token_type_enum NOT NULL DEFAULT 'refresh',
    is_revoked   BOOLEAN         NOT NULL DEFAULT FALSE,
    created_at   TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    expires_at   TIMESTAMPTZ     NOT NULL,
    revoked_at   TIMESTAMPTZ     NULL,
    replaced_by  UUID            NULL REFERENCES refresh_tokens(id) ON DELETE SET NULL,

    CONSTRAINT refresh_tokens_hash_unique UNIQUE (token_hash)
);

CREATE INDEX idx_refresh_tokens_user_id    ON refresh_tokens (user_id);
CREATE INDEX idx_refresh_tokens_hash       ON refresh_tokens (token_hash);
CREATE INDEX idx_refresh_tokens_active     ON refresh_tokens (user_id, is_revoked) WHERE is_revoked = FALSE;

-- ============================================================
-- STEP 7: Recreate the `payment_transactions` Table
-- ============================================================

CREATE TABLE payment_transactions (
    id                  UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID                NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    stripe_payment_id   VARCHAR(128)        NOT NULL,    -- Stripe PaymentIntent ID (pi_...)
    stripe_charge_id    VARCHAR(128)        NULL,        -- Stripe Charge ID (ch_...)
    amount_cents        INTEGER             NOT NULL,    -- Amount in smallest currency unit (e.g. cents)
    currency            CHAR(3)             NOT NULL DEFAULT 'USD',
    status              payment_status_enum NOT NULL DEFAULT 'pending',
    description         TEXT                NULL,
    card_last_four      CHAR(4)             NULL,        -- Last 4 digits of card (safe to store)
    card_brand          VARCHAR(20)         NULL,        -- e.g. "visa", "mastercard"
    card_exp_month      SMALLINT            NULL,
    card_exp_year       SMALLINT            NULL,
    receipt_url         TEXT                NULL,
    refund_id           VARCHAR(128)        NULL,        -- Stripe Refund ID (re_...) if refunded
    refunded_amount     INTEGER             NULL,        -- Partial refund amount in cents
    failure_code        VARCHAR(64)         NULL,        -- Stripe failure_code on decline
    failure_message     TEXT                NULL,
    idempotency_key     VARCHAR(255)        NULL,
    metadata            JSONB               NULL,        -- Arbitrary key-value pairs
    created_at          TIMESTAMPTZ         NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ         NOT NULL DEFAULT NOW(),

    CONSTRAINT payment_amount_positive CHECK (amount_cents > 0),
    CONSTRAINT payment_stripe_id_unique UNIQUE (stripe_payment_id),
    CONSTRAINT payment_idempotency_unique UNIQUE (idempotency_key)
);

CREATE INDEX idx_payments_user_id      ON payment_transactions (user_id);
CREATE INDEX idx_payments_status       ON payment_transactions (status);
CREATE INDEX idx_payments_stripe_id    ON payment_transactions (stripe_payment_id);
CREATE INDEX idx_payments_created_at   ON payment_transactions (created_at DESC);

-- Trigger: auto-update `updated_at`
CREATE TRIGGER trg_payments_updated_at
    BEFORE UPDATE ON payment_transactions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================
-- STEP 8: Seed Initial Admin User
-- ============================================================

-- NOTE: Replace the password_hash below with a real bcrypt hash in production.
-- NEVER use plaintext passwords. The value below is a placeholder ONLY.

INSERT INTO users (
    id,
    email,
    email_verified,
    password_hash,
    first_name,
    last_name,
    status
) VALUES (
    '00000000-0000-0000-0000-000000000001',
    'admin@checkout-microservice.internal',
    TRUE,
    '$2b$12$PLACEHOLDER_BCRYPT_HASH_REPLACE_IN_PRODUCTION_ENVIRONMENT',
    'System',
    'Admin',
    'active'
) ON CONFLICT (email) DO NOTHING;

INSERT INTO user_roles (user_id, role) VALUES (
    '00000000-0000-0000-0000-000000000001',
    'admin'
) ON CONFLICT DO NOTHING;

-- ============================================================
-- STEP 9: Verify Row Counts (Sanity Check Before Commit)
-- ============================================================

DO $$
DECLARE
    user_count INT;
    role_count INT;
BEGIN
    SELECT COUNT(*) INTO user_count FROM users;
    SELECT COUNT(*) INTO role_count FROM user_roles;

    RAISE NOTICE 'Migration verification — users: %, roles: %', user_count, role_count;

    IF user_count = 0 THEN
        RAISE EXCEPTION 'Migration verification failed: users table is empty after seed.';
    END IF;
END;
$$;

-- ============================================================
-- COMMIT (only if all steps above succeeded without error)
-- ============================================================

COMMIT;

-- ============================================================
-- Post-migration Notes:
-- 1. Update application DATABASE_URL to point to the new schema.
-- 2. Regenerate all active JWT tokens (SECRET_KEY rotation recommended).
-- 3. Notify Stripe webhook endpoint of any payment_method ID changes.
-- 4. Run VACUUM ANALYZE after large table operations.
-- ============================================================
