import bauplan
from bauplan.standard_expectations import expect_column_no_nulls


@bauplan.model(materialization_strategy="REPLACE")
@bauplan.python("3.12", pip={"polars": "1.37"})
def bookings_bronze(
    raw=bauplan.Model(
        "bookings_raw",
        columns=[
            "booking_id", "booking_date", "travel_date", "wedding_date",
            "package_type", "destination", "airline", "price_gbp", "num_passengers",
        ],
    ),
):
    import polars as pl
    df = pl.from_arrow(raw)
    return df.to_arrow()


@bauplan.model(materialization_strategy="REPLACE")
@bauplan.python("3.12", pip={"polars": "1.37"})
def bookings_silver(
    bronze=bauplan.Model(
        "bookings_bronze",
        columns=[
            "booking_id", "booking_date", "travel_date", "wedding_date",
            "package_type", "destination", "airline", "price_gbp", "num_passengers",
        ],
    ),
):
    import polars as pl
    df = pl.from_arrow(bronze)
    # Columns are already inferred as dates by Bauplan importer
    df = df.with_columns([
        (pl.col("travel_date") - pl.col("wedding_date"))
        .dt.total_days()
        .alias("days_travel_after_wedding"),
    ])
    return df.to_arrow()


@bauplan.expectation()
@bauplan.python("3.12", pip={"polars": "1.37"})
def test_no_null_dates(
    data=bauplan.Model(
        "bookings_silver",
        columns=["booking_id", "booking_date", "travel_date", "wedding_date"],
    ),
):
    is_valid = (
        expect_column_no_nulls(data, "booking_date")
        and expect_column_no_nulls(data, "travel_date")
        and expect_column_no_nulls(data, "wedding_date")
    )
    assert is_valid, "Null dates detected in silver layer"
    return is_valid


@bauplan.expectation()
@bauplan.python("3.12", pip={"polars": "1.37"})
def test_honeymoon_coherence(
    data=bauplan.Model(
        "bookings_silver",
        columns=["booking_id", "package_type", "days_travel_after_wedding"],
    ),
):
    import polars as pl
    df = pl.from_arrow(data)
    violations = df.filter(
        (pl.col("package_type") == "Honeymoon") &
        (pl.col("days_travel_after_wedding") > 90)
    )
    is_valid = len(violations) == 0
    assert is_valid, (
        f"Honeymoon coherence check failed: {len(violations)} bookings have "
        f"travel_date more than 90 days after wedding_date"
    )
    return is_valid


@bauplan.model(materialization_strategy="REPLACE")
@bauplan.python("3.12", pip={"polars": "1.37", "duckdb": "1.2.0"})
def bookings_gold(
    silver=bauplan.Model(
        "bookings_silver",
        columns=[
            "booking_id", "booking_date", "travel_date", "wedding_date",
            "package_type", "destination", "airline", "price_gbp",
            "num_passengers", "days_travel_after_wedding",
        ],
    ),
):
    import duckdb
    result = duckdb.sql("""
        SELECT
            package_type,
            destination,
            COUNT(*)                          AS total_bookings,
            ROUND(AVG(price_gbp), 2)          AS avg_price_gbp,
            ROUND(AVG(days_travel_after_wedding), 1) AS avg_days_after_wedding
        FROM silver
        GROUP BY package_type, destination
        ORDER BY total_bookings DESC
    """).arrow()
    return result