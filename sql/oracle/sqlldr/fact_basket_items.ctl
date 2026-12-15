-- SQL*Loader Control File: FACT_BASKET_ITEMS (Curated CSV Direct Load)
OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=10)
LOAD DATA
CHARACTERSET UTF8
INFILE '../../data/curated/fact_basket_items.csv'
TRUNCATE INTO TABLE FACT_BASKET_ITEMS
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    basket_item_key   INTEGER EXTERNAL,
    basket_key        INTEGER EXTERNAL,
    product_key       INTEGER EXTERNAL,
    date_key          INTEGER EXTERNAL,
    store_key         INTEGER EXTERNAL,
    basket_id         CHAR(30),
    product_id        CHAR(20),
    quantity          INTEGER EXTERNAL,
    line_revenue      DECIMAL EXTERNAL,
    merged_raw_lines  INTEGER EXTERNAL
)
