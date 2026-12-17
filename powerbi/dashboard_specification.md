# Power BI Dashboard Specification

## Global design system

- Canvas: 16:9 widescreen.
- Theme: dark charcoal background, Netflix-inspired red accent, white text, restrained neutral chart colors. Do not use Netflix logos or imply this is an official Netflix report.
- Font: Segoe UI or Aptos.
- Page header: report title on the left; subtitle “Public catalog metadata | Snapshot analysis” beneath it.
- Navigation: page navigator across the top or left rail.
- Tooltips: include category, distinct title count, and selected year/filter context.
- Number formatting: whole numbers with thousands separators; shares as percentages with one decimal; runtime in minutes; seasons to one decimal.
- Add a footer on every page: “Source: Kaggle — Shivam Bansal | Multi-valued country/genre categories are non-exclusive.”

## Data model prerequisites

Import:
- `fact_titles.csv`
- `bridge_title_genre.csv`
- `bridge_title_country.csv`
- `dim_genre.csv`
- `dim_country.csv`

Create `dim_date` from `powerbi/dax_measures.dax`. Mark it as the date table.

Relationships:
- `fact_titles[show_id]` 1:* `bridge_title_genre[show_id]` (single direction)
- `dim_genre[genre]` 1:* `bridge_title_genre[genre]` (single direction)
- `fact_titles[show_id]` 1:* `bridge_title_country[show_id]` (single direction)
- `dim_country[country]` 1:* `bridge_title_country[country]` (single direction)
- `dim_date[Date]` 1:* `fact_titles[date_added]` (active, single direction)

The DAX file uses `USERELATIONSHIP` for `Titles Added`; if you choose to keep the date relationship active, the measure still returns the intended date-filtered result, but you can simplify it to `Titles Added = [Total Titles]`. Avoid enabling bidirectional relationships between both bridge tables.

## Page 1 — Executive Overview

**Purpose:** Give a stakeholder a fast read on catalog scale, format mix, and addition trajectory.

### Layout
- Top row: four KPI cards.
- Middle row: annual additions line chart (left, 65% width) and format split donut (right, 35%).
- Bottom row: stacked column chart for yearly additions by content type.
- Slicers in a compact left rail or top strip.

### Visuals

| Visual | Type | Fields / measures | Notes |
|---|---|---|---|
| Catalog size | Card | `[Total Titles]` | Unique `show_id` count |
| Movie share | Card | `[Movie Share]` | Percentage |
| TV Show count | Card | `[TV Shows]` | Unique titles |
| Avg. movie runtime | Card | `[Average Movie Runtime (Minutes)]` | Minutes |
| Titles added by year | Line chart | Axis: `dim_date[Year]`; Values: `[Titles Added]` | Sort Year ascending; date-added year |
| Format mix | Donut | Legend: `fact_titles[type]`; Values: `[Total Titles]` | Movie vs TV Show |
| Additions by format | Stacked column | Axis: `dim_date[Year]`; Legend: `fact_titles[type]`; Values: `[Titles Added]` | Compare yearly mix |

### Slicers
- `dim_date[Year]` (date added)
- `fact_titles[release_year]`
- `fact_titles[type]`
- `fact_titles[rating]`

## Page 2 — Content Portfolio

**Purpose:** Show where the catalog's listed production footprint and genre breadth are concentrated.

### Layout
- Top row: top-country bar chart (left) and top-genre bar chart (right).
- Bottom row: country-by-genre matrix (left, 65%) and selected-country insight cards (right, 35%).

### Visuals

| Visual | Type | Fields / measures | Notes |
|---|---|---|---|
| Top 10 countries | Horizontal bar | Axis: `dim_country[country]`; Values: `[Country Titles]` | Visual filter: exclude Unknown; Top N = 10 by Country Titles |
| Top 10 genres | Horizontal bar | Axis: `dim_genre[genre]`; Values: `[Genre Titles]` | Visual filter: exclude Unknown; Top N = 10 by Genre Titles |
| Country × genre | Matrix | Rows: `dim_country[country]`; Columns: `dim_genre[genre]`; Values: `[Top Genre by Selected Country]` is not a matrix count; use a country-aware distinct-title measure if adding numeric cells | Optional matrix: use a dedicated `Titles by Country and Genre` measure based on country title IDs and `TREATAS` to genre bridge |
| Selected-country top genre | Card | `[Top Genre by Selected Country]` | Responds to country slicer |
| Country titles | Card | `[Country Titles]` | Responds to country slicer |

### Slicers
- `dim_country[country]`
- `dim_genre[genre]`
- `fact_titles[type]`
- `dim_date[Year]`

**Interpretation note:** A title with multiple countries or genres contributes to every applicable category. Do not present these categories as mutually exclusive shares of the whole catalog.

## Page 3 — Audience & Format

**Purpose:** Explore content classification and format characteristics. Ratings are labels in the source metadata, not observed audience demographics.

### Layout
- Top row: rating distribution by format (full width).
- Bottom row: movie runtime distribution (left) and TV season distribution (right).
- Small KPI row above charts for average movie runtime and average TV seasons.

### Visuals

| Visual | Type | Fields / measures | Notes |
|---|---|---|---|
| Ratings by format | 100% stacked bar | Axis: `fact_titles[rating]`; Legend: `fact_titles[type]`; Values: `[Total Titles]` | Include Unknown as a visible data-quality category or filter it transparently |
| Movie runtime distribution | Column histogram | Axis: `fact_titles[duration_minutes]` (create 30-minute bins); Values: `[Total Titles]` | Visual-level filter: type = Movie; exclude blank runtime |
| TV season distribution | Column chart | Axis: `fact_titles[duration_seasons]`; Values: `[Total Titles]` | Visual-level filter: type = TV Show; exclude blank seasons |
| Average movie runtime | Card | `[Average Movie Runtime (Minutes)]` | Minutes |
| Average TV seasons | Card | `[Average TV Seasons]` | Seasons |

### Slicers
- `fact_titles[type]`
- `fact_titles[rating]`
- `dim_date[Year]`
- `dim_country[country]`

**Interpretation note:** A rating category is a content classification. Do not label it as a verified age profile or actual audience segment.

## Page 4 — Catalog Evolution

**Purpose:** Separate title release timing from the date a title was added to the Netflix catalog.

### Layout
- Top: two side-by-side trend charts.
- Bottom: release-year distribution and addition-year detail table.

### Visuals

| Visual | Type | Fields / measures | Notes |
|---|---|---|---|
| Catalog additions | Line chart | Axis: `dim_date[Year]`; Values: `[Titles Added]` | Uses `date_added` |
| Additions by type | Stacked area or stacked column | Axis: `dim_date[Year]`; Legend: `fact_titles[type]`; Values: `[Titles Added]` | Uses `date_added` |
| Titles by release year | Column chart | Axis: `fact_titles[release_year]`; Values: `[Titles by Release Year]` | Exclude blank; use a sensible year range |
| Year detail | Table | `dim_date[Year]`, `[Titles Added]`, `[Titles Added Previous Year]`, `[Titles Added YoY %]` | Sort by year ascending |

### Slicers
- `fact_titles[type]`
- `fact_titles[rating]`
- `dim_country[country]`
- `dim_genre[genre]`

**Interpretation note:** Release year and addition year answer different questions. A rise in catalog additions does not establish a rise in Netflix production or content spend.

## Build QA checklist

- [ ] All five processed CSVs load without errors.
- [ ] `fact_titles[show_id]` is unique.
- [ ] `dim_date` is marked as the date table.
- [ ] Date-addition visuals use `date_added`, not `release_year`.
- [ ] Country and genre charts use distinct title counts from bridge tables.
- [ ] Unknown values are handled consistently and not silently discarded.
- [ ] Multi-valued category note is visible.
- [ ] No visual implies viewing popularity, audience size, revenue, or investment amount.
- [ ] Test slicer interactions on all four pages.
