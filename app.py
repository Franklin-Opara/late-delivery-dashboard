
import os
import pandas as pd
import plotly.express as px

from dash import Dash, dcc, html, Input, Output


# ==================================================
# 1. LOAD AND PREPARE DATA
# ==================================================

DATA_PATH = os.path.join("data", "olist_orders_clean.csv")

df = pd.read_csv(DATA_PATH)


def convert_to_bool(series):
    """Convert numeric and text boolean values safely."""
    if pd.api.types.is_bool_dtype(series):
        return series

    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .map({
            "true": True,
            "false": False,
            "1": True,
            "1.0": True,
            "0": False,
            "0.0": False,
            "yes": True,
            "no": False
        })
    )


required_columns = [
    "order_status",
    "delivered_late",
    "delivery_delay_days",
    "customer_state",
    "customer_region",
    "product_category",
    "review_score",
    "same_state"
]

missing_columns = [
    col for col in required_columns if col not in df.columns
]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")


df["delivered_late"] = convert_to_bool(df["delivered_late"])
df["same_state"] = convert_to_bool(df["same_state"])

df["delivery_delay_days"] = pd.to_numeric(
    df["delivery_delay_days"], errors="coerce"
)

df["review_score"] = pd.to_numeric(
    df["review_score"], errors="coerce"
)

# Only delivered orders with a known late/on-time outcome
analysis_df = df[
    (df["order_status"] == "delivered")
    & df["delivered_late"].notna()
].copy()


# ==================================================
# 2. DASH APPLICATION
# ==================================================

app = Dash(__name__)
server = app.server

regions = sorted(
    analysis_df["customer_region"].dropna().unique()
)

categories = sorted(
    analysis_df["product_category"].dropna().unique()
)


# ==================================================
# 3. REUSABLE COMPONENTS
# ==================================================

def kpi_card(title, element_id):
    return html.Div(
        className="kpi-card",
        children=[
            html.P(title, className="kpi-title"),
            html.H2("—", id=element_id, className="kpi-value")
        ]
    )


def chart_card(title, description, graph_id):
    return html.Div(
        className="chart-card",
        children=[
            html.H3(title, className="chart-title"),
            html.P(description, className="chart-description"),
            dcc.Graph(
                id=graph_id,
                config={"displayModeBar": True}
            )
        ]
    )


def style_figure(fig):
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=45, r=30, t=30, b=45),
        font=dict(family="Arial", size=12),
        legend_title_text=""
    )
    return fig


# ==================================================
# 4. DASHBOARD LAYOUT
# ==================================================

app.layout = html.Div(
    className="dashboard",
    children=[

        # HEADER
        html.Div(
            className="dashboard-header",
            children=[
                html.P(
                    "SEN 381 · DATA SCIENCE PROJECT",
                    className="eyebrow"
                ),
                html.H1("Late Deliveries in Online Retail"),
                html.H1("GROUP 27"),
                html.P(
                    "An analysis of delivery performance using the "
                    "Brazilian Olist e-commerce dataset.",
                    className="subtitle"
                )
            ]
        ),

        # FILTERS
        html.Div(
            className="filter-panel",
            children=[

                html.Div(
                    [
                        html.Label("Customer region"),
                        dcc.Dropdown(
                            id="region-filter",
                            options=[
                                {"label": r, "value": r}
                                for r in regions
                            ],
                            value=regions,
                            multi=True,
                            placeholder="Select regions"
                        )
                    ],
                    className="filter-control"
                ),

                html.Div(
                    [
                        html.Label("Product category"),
                        dcc.Dropdown(
                            id="category-filter",
                            options=[
                                {"label": c, "value": c}
                                for c in categories
                            ],
                            value=categories,
                            multi=True,
                            placeholder="Select categories"
                        )
                    ],
                    className="filter-control"
                )
            ]
        ),

        # KPI CARDS
        html.Div(
            className="kpi-grid",
            children=[
                kpi_card("Late delivery rate", "late-rate"),
                kpi_card("Average delay (late orders)", "avg-delay"),
                kpi_card("Average review · Late orders", "late-review"),
                kpi_card("Average review · On-time orders", "ontime-review")
            ]
        ),

        # ==================================================
        # RESEARCH QUESTION 1
        # ==================================================

        html.Div(
            className="section-heading",
            children=[
                html.H2("01 · Overall Delivery Performance"),
                html.P(
                    "What share of delivered orders arrive after "
                    "the estimated delivery date, and how many days "
                    "late are they on average?"
                )
            ]
        ),

        chart_card(
            "1. Overall Delivery Performance",
            "Number of delivered orders classified as late or on time.",
            "overall-chart"
        ),

        chart_card(
            "2. Distribution of Delivery Delay Days",
            "Distribution of the difference between actual and "
            "estimated delivery dates. Negative values indicate "
            "early deliveries; positive values indicate late deliveries.",
            "delay-distribution-chart"
        ),

        # ==================================================
        # RESEARCH QUESTION 2
        # ==================================================

        html.Div(
            className="section-heading",
            children=[
                html.H2("02 · Geographic Delivery Patterns"),
                html.P(
                    "How does the late-delivery rate differ by "
                    "customer state and across Brazil's five regions?"
                )
            ]
        ),

        html.Div(
            className="chart-grid",
            children=[
                chart_card(
                    "3. Late Delivery Rate by Customer State",
                    "States with at least 100 eligible delivered orders.",
                    "state-chart"
                ),

                chart_card(
                    "4. Late Delivery Rate by Customer Region",
                    "Comparison of late-delivery percentages across "
                    "Brazil's five regions.",
                    "region-chart"
                )
            ]
        ),

        chart_card(
            "5. Number of Late Orders by Customer Region",
            "Actual volume of late deliveries in each customer region.",
            "late-orders-region-chart"
        ),

        # ==================================================
        # RESEARCH QUESTION 3
        # ==================================================

        html.Div(
            className="section-heading",
            children=[
                html.H2("03 · Product Category"),
                html.P(
                    "How does the late-delivery rate differ "
                    "by product category?"
                )
            ]
        ),

        chart_card(
            "6. Late Delivery Rate by Product Category",
            "Categories with at least 100 eligible delivered orders.",
            "category-chart"
        ),

        # ==================================================
        # RESEARCH QUESTION 4
        # ==================================================

        html.Div(
            className="section-heading",
            children=[
                html.H2("04 · Customer Reviews"),
                html.P(
                    "Do late orders receive lower review scores "
                    "than on-time orders, and by how much?"
                )
            ]
        ),

        html.Div(
            className="chart-grid",
            children=[
                chart_card(
                    "7. Average Review Score by Delivery Outcome",
                    "Mean review score for late and on-time orders.",
                    "review-chart"
                ),

                chart_card(
                    "8. Review Score Distribution by Delivery Outcome",
                    "Distribution and spread of customer review scores "
                    "for both delivery outcomes.",
                    "review-dist-chart"
                )
            ]
        ),

        # ==================================================
        # RESEARCH QUESTION 5
        # ==================================================

        html.Div(
            className="section-heading",
            children=[
                html.H2("05 · Seller and Customer Location"),
                html.P(
                    "Are orders where the seller and customer are "
                    "in different states late more often than "
                    "same-state orders?"
                )
            ]
        ),

        chart_card(
            "9. Late Delivery Rate: Same-State vs Different-State Orders",
            "Comparison of late-delivery rates based on whether "
            "the seller and customer are in the same state.",
            "same-state-chart"
        ),

        # FOOTER
        html.Footer(
            "SEN 381 Data Science Project · "
            "Brazilian Olist E-commerce Dataset",
            className="dashboard-footer"
        )
    ]
)


# ==================================================
# 5. INTERACTIVE FILTERS AND CHART UPDATES
# ==================================================

@app.callback(

    # KPI OUTPUTS
    Output("late-rate", "children"),
    Output("avg-delay", "children"),
    Output("late-review", "children"),
    Output("ontime-review", "children"),

    # NINE CHART OUTPUTS
    Output("overall-chart", "figure"),
    Output("delay-distribution-chart", "figure"),
    Output("state-chart", "figure"),
    Output("region-chart", "figure"),
    Output("late-orders-region-chart", "figure"),
    Output("category-chart", "figure"),
    Output("review-chart", "figure"),
    Output("review-dist-chart", "figure"),
    Output("same-state-chart", "figure"),

    # FILTER INPUTS
    Input("region-filter", "value"),
    Input("category-filter", "value")
)

def update_dashboard(selected_regions, selected_categories):

    # APPLY FILTERS
    filtered = analysis_df.copy()

    if selected_regions:
        filtered = filtered[
            filtered["customer_region"].isin(selected_regions)
        ]
    else:
        filtered = filtered.iloc[0:0]

    if selected_categories:
        filtered = filtered[
            filtered["product_category"].isin(selected_categories)
        ]
    else:
        filtered = filtered.iloc[0:0]

    late = filtered[filtered["delivered_late"] == True]
    on_time = filtered[filtered["delivered_late"] == False]

    total_orders = len(filtered)

    # ==================================================
    # KPI CALCULATIONS
    # ==================================================

    late_rate = (
        len(late) / total_orders * 100
        if total_orders > 0 else 0
    )

    average_delay = late["delivery_delay_days"].mean()
    late_review = late["review_score"].mean()
    ontime_review = on_time["review_score"].mean()

    late_rate_text = f"{late_rate:.2f}%"

    delay_text = (
        f"{average_delay:.2f} days"
        if pd.notna(average_delay) else "N/A"
    )

    late_review_text = (
        f"{late_review:.2f} / 5"
        if pd.notna(late_review) else "N/A"
    )

    ontime_review_text = (
        f"{ontime_review:.2f} / 5"
        if pd.notna(ontime_review) else "N/A"
    )

    # ==================================================
    # CHART 1: OVERALL DELIVERY PERFORMANCE
    # ==================================================

    outcome_data = pd.DataFrame({
        "Delivery outcome": ["Late", "On time"],
        "Orders": [len(late), len(on_time)]
    })

    fig_overall = px.bar(
        outcome_data,
        x="Delivery outcome",
        y="Orders",
        text="Orders",
        labels={"Orders": "Number of orders"}
    )

    fig_overall.update_traces(textposition="outside")
    style_figure(fig_overall)

    # ==================================================
    # CHART 2: DISTRIBUTION OF DELIVERY DELAY DAYS
    # ==================================================

    delay_data = filtered[
        filtered["delivery_delay_days"].notna()
    ].copy()

    delay_data["Delivery outcome"] = delay_data[
        "delivered_late"
    ].map({
        True: "Late",
        False: "On time"
    })

    fig_delay = px.histogram(
        delay_data,
        x="delivery_delay_days",
        color="Delivery outcome",
        nbins=50,
        barmode="overlay",
        opacity=0.7,
        labels={
            "delivery_delay_days": "Delivery delay (days)",
            "count": "Number of orders"
        }
    )

    fig_delay.add_vline(
        x=0,
        line_dash="dash",
        line_width=2,
        annotation_text="Estimated delivery date"
    )

    style_figure(fig_delay)

    # ==================================================
    # CHART 3: LATE DELIVERY RATE BY CUSTOMER STATE
    # ==================================================

    state_data = (
        filtered.groupby("customer_state")
        .agg(
            total_orders=("delivered_late", "count"),
            late_orders=("delivered_late", "sum")
        )
        .reset_index()
    )

    state_data = state_data[
        state_data["total_orders"] >= 100
    ].copy()

    state_data["late_rate"] = (
        state_data["late_orders"]
        / state_data["total_orders"] * 100
    )

    state_data = state_data.sort_values(
        "late_rate", ascending=True
    )

    fig_state = px.bar(
        state_data,
        x="late_rate",
        y="customer_state",
        orientation="h",
        labels={
            "late_rate": "Late delivery rate (%)",
            "customer_state": "Customer state"
        }
    )

    style_figure(fig_state)

    # ==================================================
    # CHART 4: LATE DELIVERY RATE BY CUSTOMER REGION
    # ==================================================

    region_data = (
        filtered.groupby("customer_region")
        .agg(
            total_orders=("delivered_late", "count"),
            late_orders=("delivered_late", "sum")
        )
        .reset_index()
    )

    region_data["late_rate"] = (
        region_data["late_orders"]
        / region_data["total_orders"] * 100
    )

    fig_region = px.bar(
        region_data,
        x="customer_region",
        y="late_rate",
        text="late_rate",
        labels={
            "customer_region": "Customer region",
            "late_rate": "Late delivery rate (%)"
        }
    )

    fig_region.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside"
    )

    style_figure(fig_region)

    # ==================================================
    # CHART 5: NUMBER OF LATE ORDERS BY REGION
    # ==================================================

    late_region_data = (
        late.groupby("customer_region")
        .size()
        .reset_index(name="late_orders")
    )

    fig_late_region = px.bar(
        late_region_data,
        x="customer_region",
        y="late_orders",
        text="late_orders",
        labels={
            "customer_region": "Customer region",
            "late_orders": "Number of late orders"
        }
    )

    fig_late_region.update_traces(
        textposition="outside"
    )

    style_figure(fig_late_region)

    # ==================================================
    # CHART 6: LATE DELIVERY RATE BY PRODUCT CATEGORY
    # ==================================================

    category_data = (
        filtered.groupby("product_category")
        .agg(
            total_orders=("delivered_late", "count"),
            late_orders=("delivered_late", "sum")
        )
        .reset_index()
    )

    category_data = category_data[
        category_data["total_orders"] >= 100
    ].copy()

    category_data["late_rate"] = (
        category_data["late_orders"]
        / category_data["total_orders"] * 100
    )

    category_data = category_data.sort_values(
        "late_rate", ascending=True
    )

    fig_category = px.bar(
        category_data,
        x="late_rate",
        y="product_category",
        orientation="h",
        labels={
            "late_rate": "Late delivery rate (%)",
            "product_category": "Product category"
        }
    )
    fig_category.update_layout(
        height=900
    )

    style_figure(fig_category)

    # ==================================================
    # CHART 7: AVERAGE REVIEW SCORE BY DELIVERY OUTCOME
    # ==================================================

    review_data = filtered[
        filtered["review_score"].notna()
    ].copy()

    review_data["delivery_outcome"] = review_data[
        "delivered_late"
    ].map({
        True: "Late",
        False: "On time"
    })

    review_summary = (
        review_data.groupby("delivery_outcome")["review_score"]
        .mean()
        .reindex(["Late", "On time"])
        .reset_index()
    )

    fig_review = px.bar(
        review_summary,
        x="delivery_outcome",
        y="review_score",
        text="review_score",
        range_y=[0, 5],
        labels={
            "delivery_outcome": "Delivery outcome",
            "review_score": "Average review score"
        }
    )

    fig_review.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside"
    )

    style_figure(fig_review)

    # ==================================================
    # CHART 8: REVIEW SCORE DISTRIBUTION
    # ==================================================

    fig_review_dist = px.box(
        review_data,
        x="delivery_outcome",
        y="review_score",
        color="delivery_outcome",
        category_orders={
            "delivery_outcome": ["Late", "On time"]
        },
        labels={
            "delivery_outcome": "Delivery outcome",
            "review_score": "Review score"
        }
    )

    style_figure(fig_review_dist)

    # ==================================================
    # CHART 9: SAME-STATE VS DIFFERENT-STATE
    # ==================================================

    location_data = filtered[
        filtered["same_state"].notna()
    ].copy()

    location_data["location_type"] = location_data[
        "same_state"
    ].map({
        True: "Same state",
        False: "Different states"
    })

    location_summary = (
        location_data.groupby("location_type")
        .agg(
            total_orders=("delivered_late", "count"),
            late_orders=("delivered_late", "sum")
        )
        .reindex(["Same state", "Different states"])
        .reset_index()
    )

    location_summary["late_rate"] = (
        location_summary["late_orders"]
        / location_summary["total_orders"] * 100
    )

    fig_same_state = px.bar(
        location_summary,
        x="location_type",
        y="late_rate",
        text="late_rate",
        labels={
            "location_type": "Seller and customer location",
            "late_rate": "Late delivery rate (%)"
        }
    )

    fig_same_state.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside"
    )

    style_figure(fig_same_state)

    # ==================================================
    # RETURN ALL KPI VALUES AND NINE CHARTS
    # ==================================================

    return (
        late_rate_text,
        delay_text,
        late_review_text,
        ontime_review_text,

        fig_overall,
        fig_delay,
        fig_state,
        fig_region,
        fig_late_region,
        fig_category,
        fig_review,
        fig_review_dist,
        fig_same_state
    )


# ==================================================
# 6. RUN APPLICATION
# ==================================================

if __name__ == "__main__":
    app.run(debug=True)
