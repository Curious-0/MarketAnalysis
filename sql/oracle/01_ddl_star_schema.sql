-- ============================================================================
-- 01_ddl_star_schema.sql
-- Market Basket Analysis: Retail Product Affinity Data Warehouse (Oracle 19c/21c)
-- Creates Staging, Star Schema Dimensions, Fact Tables, Config & Audit Tables
-- ============================================================================

-- Idempotent cleanup
BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'MBA_VERIFICATION_LOG', 'CONFIG_MBA_THRESHOLDS',
            'FACT_BASKET_ITEMS', 'FACT_BASKETS', 'STG_RAW_BASKET_LINES',
            'DIM_DATE', 'DIM_PRODUCT', 'DIM_STORE'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

BEGIN
    FOR s IN (
        SELECT sequence_name FROM user_sequences
        WHERE sequence_name IN ('SEQ_BASKET_KEY', 'SEQ_BASKET_ITEM_KEY', 'SEQ_VERIFY_LOG_ID')
    ) LOOP
        EXECUTE IMMEDIATE 'DROP SEQUENCE ' || s.sequence_name;
    END LOOP;
END;
/

CREATE SEQUENCE SEQ_BASKET_KEY      START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE SEQ_BASKET_ITEM_KEY START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE SEQ_VERIFY_LOG_ID   START WITH 1 INCREMENT BY 1 NOCACHE;

-- 1. Staging Table: Raw POS / E-Commerce Basket Lines
CREATE TABLE STG_RAW_BASKET_LINES (
    raw_line_id       VARCHAR2(20)   NOT NULL,
    basket_id         VARCHAR2(30),
    line_number       NUMBER(6),
    txn_timestamp     VARCHAR2(30),
    store_id          VARCHAR2(15),
    store_name        VARCHAR2(60),
    channel           VARCHAR2(25),
    product_id        VARCHAR2(20),
    product_name_raw  VARCHAR2(100),
    category_raw      VARCHAR2(60),
    quantity          NUMBER(10,2),
    unit_price        NUMBER(10,2),
    line_status       VARCHAR2(20),
    loaded_at         TIMESTAMP      DEFAULT SYSTIMESTAMP NOT NULL
);

-- 2. Dimension: Date
CREATE TABLE DIM_DATE (
    date_key      NUMBER(8)     CONSTRAINT PK_DIM_DATE PRIMARY KEY,
    full_date     DATE          NOT NULL,
    year_num      NUMBER(4)     NOT NULL,
    quarter_num   NUMBER(1)     NOT NULL CHECK (quarter_num BETWEEN 1 AND 4),
    month_num     NUMBER(2)     NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name    VARCHAR2(15)  NOT NULL,
    year_month    VARCHAR2(7)   NOT NULL,
    day_of_month  NUMBER(2)     NOT NULL,
    day_of_week   NUMBER(1)     NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    day_name      VARCHAR2(10)  NOT NULL,
    is_weekend    CHAR(1)       NOT NULL CHECK (is_weekend IN ('Y', 'N'))
);

CREATE INDEX IDX_DIM_DATE_YM ON DIM_DATE (year_month);

-- 3. Dimension: Product
CREATE TABLE DIM_PRODUCT (
    product_key      NUMBER(10)    CONSTRAINT PK_DIM_PRODUCT PRIMARY KEY,
    product_id       VARCHAR2(20)  NOT NULL CONSTRAINT UK_DIM_PROD_ID UNIQUE,
    product_name     VARCHAR2(80)  NOT NULL CONSTRAINT UK_DIM_PROD_NAME UNIQUE,
    category_name    VARCHAR2(50)  NOT NULL,
    department_name  VARCHAR2(40)  NOT NULL,
    unit_price       NUMBER(10,2)  NOT NULL CHECK (unit_price > 0),
    is_rare_item     CHAR(1)       NOT NULL CHECK (is_rare_item IN ('Y', 'N'))
);

CREATE INDEX IDX_DIM_PROD_CAT ON DIM_PRODUCT (category_name);

-- 4. Dimension: Store / Channel
CREATE TABLE DIM_STORE (
    store_key   NUMBER(10)    CONSTRAINT PK_DIM_STORE PRIMARY KEY,
    store_id    VARCHAR2(20)  NOT NULL CONSTRAINT UK_DIM_STORE_ID UNIQUE,
    store_name  VARCHAR2(60)  NOT NULL,
    region      VARCHAR2(40)  NOT NULL,
    channel     VARCHAR2(25)  NOT NULL CHECK (channel IN ('In-Store', 'E-Commerce'))
);

-- 5. Fact Table: Baskets (Grain: 1 row per valid basket, incl. single-item baskets)
CREATE TABLE FACT_BASKETS (
    basket_key             NUMBER(12)    DEFAULT SEQ_BASKET_KEY.NEXTVAL CONSTRAINT PK_FACT_BASKETS PRIMARY KEY,
    basket_id              VARCHAR2(30)  NOT NULL CONSTRAINT UK_FACT_BASKET_ID UNIQUE,
    date_key               NUMBER(8)     NOT NULL CONSTRAINT FK_BASKET_DATE  REFERENCES DIM_DATE(date_key),
    store_key              NUMBER(10)    NOT NULL CONSTRAINT FK_BASKET_STORE REFERENCES DIM_STORE(store_key),
    year_month             VARCHAR2(7)   NOT NULL,
    txn_timestamp          TIMESTAMP     NOT NULL,
    distinct_item_count    NUMBER(5)     NOT NULL CHECK (distinct_item_count >= 1),
    total_units            NUMBER(8)     NOT NULL CHECK (total_units >= 1),
    basket_revenue         NUMBER(12,2)  NOT NULL CHECK (basket_revenue > 0),
    is_single_item_basket  CHAR(1)       NOT NULL CHECK (is_single_item_basket IN ('Y', 'N')),
    CONSTRAINT CHK_SINGLE_ITEM_FLAG CHECK (
        (distinct_item_count = 1 AND is_single_item_basket = 'Y') OR
        (distinct_item_count >= 2 AND is_single_item_basket = 'N')
    )
);

CREATE INDEX IDX_FACT_BASKETS_DATE   ON FACT_BASKETS (date_key);
CREATE INDEX IDX_FACT_BASKETS_STORE  ON FACT_BASKETS (store_key);
CREATE INDEX IDX_FACT_BASKETS_YM     ON FACT_BASKETS (year_month);
CREATE INDEX IDX_FACT_BASKETS_SINGLE ON FACT_BASKETS (is_single_item_basket);

-- 6. Fact Table: Basket Items (Grain: 1 row per unique (basket_key, product_key))
-- Enforces binary basket-product presence so self-joins never inflate co-occurrence.
CREATE TABLE FACT_BASKET_ITEMS (
    basket_item_key   NUMBER(14)    DEFAULT SEQ_BASKET_ITEM_KEY.NEXTVAL CONSTRAINT PK_FACT_BASKET_ITEMS PRIMARY KEY,
    basket_key        NUMBER(12)    NOT NULL CONSTRAINT FK_FBI_BASKET  REFERENCES FACT_BASKETS(basket_key),
    product_key       NUMBER(10)    NOT NULL CONSTRAINT FK_FBI_PRODUCT REFERENCES DIM_PRODUCT(product_key),
    date_key          NUMBER(8)     NOT NULL CONSTRAINT FK_FBI_DATE    REFERENCES DIM_DATE(date_key),
    store_key         NUMBER(10)    NOT NULL CONSTRAINT FK_FBI_STORE   REFERENCES DIM_STORE(store_key),
    basket_id         VARCHAR2(30)  NOT NULL,
    product_id        VARCHAR2(20)  NOT NULL,
    quantity          NUMBER(8)     NOT NULL CHECK (quantity >= 1),
    line_revenue      NUMBER(12,2)  NOT NULL CHECK (line_revenue > 0),
    merged_raw_lines  NUMBER(4)     DEFAULT 1 NOT NULL CHECK (merged_raw_lines >= 1),
    CONSTRAINT UK_BASKET_PRODUCT_UNIQ UNIQUE (basket_key, product_key)
);

CREATE INDEX IDX_FBI_BASKET_PROD ON FACT_BASKET_ITEMS (basket_key, product_key);
CREATE INDEX IDX_FBI_PROD_BASKET ON FACT_BASKET_ITEMS (product_key, basket_key);

-- 7. Configurable MBA Threshold Parameters
CREATE TABLE CONFIG_MBA_THRESHOLDS (
    config_id         NUMBER(4)     CONSTRAINT PK_MBA_CONFIG PRIMARY KEY,
    config_name       VARCHAR2(40)  NOT NULL CONSTRAINT UK_MBA_CONFIG_NAME UNIQUE,
    min_support       NUMBER(8,6)   NOT NULL CHECK (min_support > 0 AND min_support < 1),
    min_confidence    NUMBER(8,6)   NOT NULL CHECK (min_confidence > 0 AND min_confidence <= 1),
    min_lift          NUMBER(8,4)   NOT NULL CHECK (min_lift >= 0),
    min_pair_baskets  NUMBER(8)     NOT NULL CHECK (min_pair_baskets >= 1),
    is_active         CHAR(1)       DEFAULT 'Y' NOT NULL CHECK (is_active IN ('Y', 'N'))
);

INSERT INTO CONFIG_MBA_THRESHOLDS (config_id, config_name, min_support, min_confidence, min_lift, min_pair_baskets, is_active)
VALUES (1, 'DEFAULT_PRODUCTION', 0.015000, 0.200000, 1.2000, 20, 'Y');

-- 8. Verification Audit Log
CREATE TABLE MBA_VERIFICATION_LOG (
    log_id                 NUMBER(10)    DEFAULT SEQ_VERIFY_LOG_ID.NEXTVAL CONSTRAINT PK_MBA_VERIFY_LOG PRIMARY KEY,
    checked_at             TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
    total_baskets          NUMBER(10)    NOT NULL,
    single_item_baskets    NUMBER(10)    NOT NULL,
    observed_pairs         NUMBER(10)    NOT NULL,
    qualifying_pairs       NUMBER(10)    NOT NULL,
    qualifying_rules       NUMBER(10)    NOT NULL,
    duplicate_grain_check  NUMBER(10)    NOT NULL,
    verification_status    VARCHAR2(20)  NOT NULL
);

COMMIT;
