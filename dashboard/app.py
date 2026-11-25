"""E-commerce Analytics Dashboard — Plotly Dash."""
import utils.net
import utils.clients
import utils.http_session
import utils.transport
import utils.session
import os
import sys

import dash
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, dcc, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEAT = os.path.join(ROOT, "data", "processed", "features")
PROC = os.path.join(ROOT, "data", "processed")

order_facts = pd.read_parquet(os.path.join(FEAT, "order_facts.parquet"))
customer_features = pd.read_parquet(os.path.join(FEAT, "customer_features.parquet"))
product_features = pd.read_csv(os.path.join(FEAT, "product_features.csv"))
reviews = pd.read_parquet(os.path.join(PROC, "reviews.parquet"))
sessions = pd.read_parquet(os.path.join(PROC, "website_sessions.parquet"))

# KPIs
total_revenue = order_facts["revenue_usd"].sum()
total_orders = len(order_facts)
total_customers = len(customer_features)
avg_order_value = order_facts["revenue_usd"].mean()
repeat_rate = customer_features["is_repeat_customer"].mean() * 100
avg_rating = reviews["rating"].mean()
conversion_rate = sessions["converted"].mean() * 100

monthly = order_facts.groupby("order_yyyymm").agg(
    revenue=("revenue_usd", "sum"), orders=("order_id", "count")
).reset_index()

rfm_counts = customer_features["rfm_segment"].value_counts().reset_index()
rfm_counts.columns = ["segment", "count"]

top_products = product_features.nlargest(10, "total_revenue_usd")[
    ["product_name", "total_revenue_usd", "units_sold", "avg_rating"]
]

channel_rev = order_facts.groupby("channel")["revenue_usd"].sum().reset_index().sort_values("revenue_usd", ascending=True)

funnel = pd.DataFrame({
    "stage": ["Sessions", "Converted Sessions", "Orders", "Repeat Orders"],
    "count": [
        len(sessions),
        sessions["converted"].sum(),
        total_orders,
        customer_features["is_repeat_customer"].sum(),
    ],
})


def _kpi_card(label, value):
    return html.Div(
        style={"background": "white", "borderRadius": "8px", "padding": "16px", "boxShadow": "0 2px 4px rgba(0,0,0,0.08)"},
        children=[
            html.Div(label, style={"fontSize": "12px", "color": "#888", "marginBottom": "4px"}),
            html.Div(value, style={"fontSize": "22px", "fontWeight": "bold", "color": "#1a1a2e"}),
        ],
    )


app = dash.Dash(__name__, title="E-Commerce Analytics Dashboard")
app.layout = html.Div(
    style={"fontFamily": "Segoe UI, sans-serif", "background": "#f4f6f9", "padding": "20px"},
    children=[
        html.H1("E-Commerce Analytics Dashboard", style={"color": "#1a1a2e"}),
        html.P("Data Analytics Playground — Phases 1-4 complete", style={"color": "#666"}),

        html.Div(
            style={"display": "grid", "gridTemplateColumns": "repeat(6, 1fr)", "gap": "12px", "marginBottom": "24px"},
            children=[
                _kpi_card("Total Revenue", f"${total_revenue:,.0f}"),
                _kpi_card("Total Orders", f"{total_orders:,}"),
                _kpi_card("Customers", f"{total_customers:,}"),
                _kpi_card("Avg Order Value", f"${avg_order_value:,.2f}"),
                _kpi_card("Repeat Rate", f"{repeat_rate:.1f}%"),
                _kpi_card("Avg Rating", f"{avg_rating:.2f}"),
            ],
        ),

        html.Div(
            style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px"},
            children=[
                dcc.Graph(figure=px.line(monthly, x="order_yyyymm", y="revenue", title="Monthly Revenue (USD)",
                                         markers=True).update_layout(template="plotly_white")),
                dcc.Graph(figure=px.bar(rfm_counts, x="count", y="segment", orientation="h",
                                        title="RFM Customer Segments", color="count",
                                        color_continuous_scale="Blues").update_layout(template="plotly_white", showlegend=False)),
                dcc.Graph(figure=px.bar(channel_rev, x="revenue_usd", y="channel", orientation="h",
                                        title="Revenue by Channel", color="revenue_usd",
                                        color_continuous_scale="Teal").update_layout(template="plotly_white", showlegend=False)),
                dcc.Graph(figure=px.funnel(funnel, x="count", y="stage", title="Conversion Funnel").update_layout(template="plotly_white")),
            ],
        ),

        html.H3("Top 10 Products by Revenue", style={"marginTop": "24px"}),
        dash.dash_table.DataTable(
            data=top_products.to_dict("records"),
            columns=[{"name": c, "id": c} for c in top_products.columns],
            style_cell={"textAlign": "left", "padding": "8px"},
            style_header={"backgroundColor": "#1a1a2e", "color": "white", "fontWeight": "bold"},
            style_table={"overflowX": "auto"},
        ),
    ],
)


if __name__ == "__main__":
    print("Starting dashboard at http://127.0.0.1:8050")
    app.run(debug=True, port=8050)
