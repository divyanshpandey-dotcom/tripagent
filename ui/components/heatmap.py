import calendar
import plotly.graph_objects as go
from models.schemas import PriceSnapshot


LABEL_COLORS = {
    "cheap": "#2ecc71",
    "moderate": "#f39c12",
    "expensive": "#e74c3c",
}


def render_price_heatmap(price_snapshot: PriceSnapshot, month: str, year: int):
    """Return a Plotly figure showing price levels across the month."""
    month_num = list(calendar.month_name).index(month.capitalize())
    cal = calendar.monthcalendar(year, month_num)

    z = []
    text = []
    for week in cal:
        z_row = []
        text_row = []
        for day in week:
            if day == 0:
                z_row.append(None)
                text_row.append("")
            else:
                label = _get_day_label(day, price_snapshot)
                z_row.append({"cheap": 1, "moderate": 2, "expensive": 3}.get(label, 0))
                text_row.append(str(day))
        z.append(z_row)
        text.append(text_row)

    fig = go.Figure(data=go.Heatmap(
        z=z,
        text=text,
        texttemplate="%{text}",
        textfont={"size": 16, "color": "white"},
        colorscale=[
            [0, "#ecf0f1"],
            [0.33, "#2ecc71"],
            [0.66, "#f39c12"],
            [1.0, "#e74c3c"],
        ],
        showscale=False,
        xgap=3,
        ygap=3,
    ))

    fig.update_layout(
        title=f"Price Calendar — {month} {year}",
        xaxis=dict(
            tickmode="array",
            tickvals=list(range(7)),
            ticktext=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
            side="top",
        ),
        yaxis=dict(autorange="reversed", showticklabels=False),
        height=300,
        margin=dict(l=20, r=20, t=60, b=20),
    )
    return fig


def _get_day_label(day: int, snapshot: PriceSnapshot) -> str:
    """Determine price label for a specific day based on price_by_period ranges."""
    for period in snapshot.price_by_period:
        dr = period.date_range.lower()
        # Try to parse "apr 1-7" or "april 1-14" style ranges
        for month_prefix in ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
                             "january", "february", "march", "april", "may", "june", "july", "august",
                             "september", "october", "november", "december"]:
            if month_prefix in dr:
                nums = [int(s) for s in dr.split() if s.isdigit()] + \
                       [int(s) for part in dr.split() for s in part.split("-") if s.isdigit()]
                nums = sorted(set(nums))
                if len(nums) >= 2 and nums[0] <= day <= nums[-1]:
                    return period.label
                elif len(nums) == 1 and nums[0] == day:
                    return period.label
    return "moderate"
