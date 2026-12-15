-- SQL*Loader Control File: STG_RAW_BASKET_LINES
OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=50)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/raw/raw_retail_baskets.csv'
TRUNCATE INTO TABLE STG_RAW_BASKET_LINES
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    raw_line_id       CHAR(20),
    basket_id         CHAR(30),
    line_number       INTEGER EXTERNAL,
    txn_timestamp     CHAR(30),
    store_id          CHAR(15),
    store_name        CHAR(60),
    channel           CHAR(25),
    product_id        CHAR(20),
    product_name_raw  CHAR(100),
    category_raw      CHAR(60),
    quantity          DECIMAL EXTERNAL,
    unit_price        DECIMAL EXTERNAL,
    line_status       CHAR(20)
)
