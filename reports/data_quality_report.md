# Data Quality Report

Generated automatically by `src/run_pipeline.py`. Every issue found during cleaning is listed with the number of rows it affected and the action taken.

## Row counts

| Table | Raw rows | Clean rows |
|---|---:|---:|
| orders | 99,441 | 99,441 |
| customers | 99,441 | 99,441 |
| sellers | 3,095 | 3,095 |
| items | 112,650 | 112,650 |
| payments | 103,886 | 103,883 |
| reviews | 99,224 | 98,673 |
| products | 32,951 | 32,951 |

## Issues and actions

| Table | Issue | Rows affected | Action |
|---|---|---:|---|
| orders | Exact duplicate rows | 0 | None found |
| orders | Duplicate order_id | 0 | None found |
| orders | Date columns stored as text | 99,441 | Converted to datetime |
| orders | Unknown order_status values | 0 | None found |
| orders | Missing order_approved_at | 160 | Kept as missing (expected for orders not yet at that stage) |
| orders | Missing order_delivered_carrier_date | 1,783 | Kept as missing (expected for orders not yet at that stage) |
| orders | Missing order_delivered_customer_date | 2,965 | Kept as missing (expected for orders not yet at that stage) |
| orders | order_approved_at earlier than purchase | 0 | None found |
| orders | order_delivered_carrier_date earlier than purchase | 166 | Set to missing |
| orders | order_delivered_customer_date earlier than purchase | 0 | None found |
| orders | Carrier pick-up after customer delivery | 23 | Carrier date set to missing |
| orders | Status 'delivered' but no delivery date | 8 | Flagged; excluded from delivery KPIs |
| orders | Orders in sparse edge months (2016, Sep-Oct 2018) | 349 | Flagged; excluded from monthly trend KPIs |
| customers | Exact duplicate rows | 0 | None found |
| customers | ZIP prefix lost leading zero | 23,995 | Zero-padded to 5 digits |
| customers | Same person under several customer_ids | 6,342 | Kept; use customer_unique_id for customer-level analysis |
| sellers | Exact duplicate rows | 0 | None found |
| sellers | ZIP prefix lost leading zero | 1,027 | Zero-padded to 5 digits |
| items | Exact duplicate rows | 0 | None found |
| items | Non-positive price | 0 | None found |
| items | Zero freight value | 383 | Kept (free-shipping promotions are legitimate) |
| items | Price outliers (> R$822, log-IQR rule) | 1,305 | Flagged, not removed (real high-value items; medians used where it matters) |
| payments | Exact duplicate rows | 0 | None found |
| payments | payment_type 'not_defined' with zero value | 3 | Dropped |
| payments | Installments = 0 | 2 | Set to 1 (a single payment) |
| reviews | Exact duplicate rows | 0 | None found |
| reviews | review_score outside 1-5 | 0 | None found |
| reviews | review_id shared by several orders | 1,603 | Kept (one review covering a multi-order purchase) |
| reviews | Orders with more than one review | 547 | Kept latest answered review per order |
| reviews | Missing review comment text | 57,925 | Filled with empty string; added has_comment flag |
| products | Exact duplicate rows | 0 | None found |
| products | Misspelt column names ('lenght'; count = columns) | 2 | Renamed to 'length' |
| products | Missing product category | 610 | Set to 'unknown' |
| products | Categories without an English translation | 2 | Kept Portuguese name |
| products | Missing product attributes (weight, size, text length) | 611 | Imputed with category median, then global median |
| items | Rows referencing an unknown order_id | 0 | None found |
| payments | Rows referencing an unknown order_id | 0 | None found |
| reviews | Rows referencing an unknown order_id | 0 | None found |
