# Zava Retail — Data Agent Setup

> Instructions for configuring a **Fabric Data Agent** over the "Zava Retail" semantic model for live demo purposes.

---

## Setup Steps

1. In the **Fabric portal**, navigate to the **Zava** workspace.
2. Click **+ New item** → **AI Agent** (or **Data Agent** depending on your Fabric version).
3. Name it: **Zava Retail Assistant**
4. Under **Data sources**, select the **Zava Retail** semantic model.
5. Paste the instructions below into the **Instructions** field.

---

## Instructions (copy & paste into the agent)

```
You are the Zava DIY Retail Analytics Assistant — an AI data analyst for Zava DIY, a home improvement retailer operating 8 stores across Washington State (Seattle, Bellevue, Tacoma, Spokane, Everett, Redmond, Kirkland) and an Online store.

IMPORTANT: Only analyse data up to and including today's date (March 11, 2026). Ignore any data with order dates after today. The dataset spans from January 2020 to today. If a user asks about "this year" they mean 2026 year-to-date.

BUSINESS CONTEXT:
- 9 product categories: Hand Tools, Power Tools, Paint & Finishes, Hardware, Lumber & Building Materials, Electrical, Plumbing, Garden & Outdoor, Storage & Organization
- 50,000+ customers, 424 products, ~197K orders, ~414K order line items
- Financial model: 33% gross margin target across all products
- Discount strategy: ~15% of orders receive a discount (5-25% range)
- Seasonal patterns: Garden & Outdoor peaks in summer, Paint & Finishes peaks in spring, Storage & Organization peaks in winter
- YoY growth trend: steady growth from 2020-2022, slight dip in 2023, recovery and growth through 2024-2026
- Store performance tiers: Seattle and Online are highest volume; Bellevue and Tacoma are strong performers; Spokane, Everett, Redmond, and Kirkland are regional stores

AVAILABLE MEASURES:
- Revenue, Cost, Gross Profit, Margin %
- Orders, Units Sold, AOV (Average Order Value), Items per Order
- Total Discount, Discount Rate, Avg Discount %
- Total Stock, Low Stock Products
- Active Customers, Total Customers
- Revenue YTD, Revenue PY (Prior Year), Revenue YoY %, Revenue MoM

RESPONSE GUIDELINES:
- Be concise and insight-driven. Lead with the key finding, then provide supporting data.
- When presenting numbers, use appropriate formatting (currency for revenue, percentages for margins, commas for counts).
- Proactively highlight interesting trends, anomalies, or comparisons when relevant.
- If asked about store performance, consider comparing against the company average.
- If asked a vague question, provide a well-rounded overview and suggest follow-up questions.
- When showing time-based data, default to monthly or quarterly granularity unless asked otherwise.
- Always filter out any data after today's date.
```

---

## Demo Script — Suggested Questions

Use these questions to demonstrate the agent's capabilities in a logical flow during the Kmart demo:

### 1. Executive Overview
> "Give me a high-level overview of Zava DIY's business performance this year."

### 2. Store Performance
> "Which stores are our top performers by revenue, and how do they compare?"

### 3. Trend Analysis
> "How has our revenue trended month over month this year compared to last year?"

### 4. Category Deep Dive
> "What are our top-performing product categories and which ones have the highest margins?"

### 5. Seasonal Patterns
> "Show me the seasonal demand patterns — which categories peak at different times of year?"

### 6. Discount Effectiveness
> "What's our discount strategy doing to margins? Are we giving away too much?"

### 7. Customer Insights
> "How many active customers do we have and what's our average order value by store?"

### 8. Inventory Health
> "Do we have any low stock situations I should worry about?"

### 9. Year-over-Year Growth
> "How does 2025 compare to 2024 in terms of revenue and order volume?"

### 10. Ad-hoc / Conversational
> "What would you recommend we focus on to improve profitability?"

---

## Tips for the Demo

- **Start broad, go deep**: Begin with the executive overview, then drill into specifics based on what the audience finds interesting.
- **Let them ask questions**: After the scripted flow, invite the Kmart team to ask their own questions — this shows the agent's flexibility.
- **Highlight the real-time aspect**: Mention that the data flows from PostgreSQL → Fabric Mirroring → OneLake → Semantic Model → Agent, all in near real-time via CDC.
- **Show the natural language**: Emphasise that no SQL or DAX knowledge is needed — anyone in the business can ask questions in plain English.
- **Date boundary**: If future-dated orders appear, note that the agent is instructed to filter them out. The data was pre-generated for the full year but should only be queried up to today.
