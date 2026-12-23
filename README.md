# PinHeat

Check where a business ranks on Google Maps from a Dify agent, chatflow or workflow. [PinHeat](https://pinheat.com)
runs the same Google Maps search from a grid of points around the business, the way customers nearby see it, and
returns the rank at every point, the share of points in the top 3 and the competitors that win instead.

Use it for local SEO reports, weekly rank tracking, or an agent that answers "where does this business show up on the
map, and who beats it?".

## Tools

**Rank scan** finds the business, runs a geo-grid scan and waits for the results (1 to 5 minutes).

| Parameter | Set by | What it does |
| --- | --- | --- |
| Business | model or you | Business name and city, plus the street if it has several locations |
| Keyword | model or you | The search a customer types, for example `pizza` or `emergency plumber` |
| Country | model or you | Two-letter code of the business, for example `US`. Default `US` |
| Google Maps id | model or you | The `cid` of the right business, only when an earlier call returned several matches |
| Grid size | you | 3 x 3 up to 9 x 9. A scan costs one point per grid point |
| Spacing | you | 0.5 to 5 km between grid points |

The grid size is a form setting, not a model parameter, so an agent can't raise the cost of a call. If several
businesses match the name, nothing is spent: the tool lists them with their `cid`, and the next call picks one.

**Get scan** reads a scan by its id or its `pinheat.com/s/` link. It is free and needs no points.

Both tools return:

- `text`: a short summary a model can read, with the ranks north to south and a link to the report
- `json`: the business, grid, points found, points in the top 3, average rank, the top 5 competitors with how often
  they rank in the top 3, the rank at every point, and the report URL

## Setup

1. Create a PinHeat account. New accounts get free points to try a scan; more are on the
   [pricing page](https://pinheat.com/pricing), with no subscription.
2. Create an API key on the [API page](https://pinheat.com/dashboard/api) of the dashboard.
3. In Dify, install **PinHeat**, open **Tools > PinHeat > Authorize** and paste the key. Saving it reads your account
   and spends no points.
4. Add **Rank scan** or **Get scan** to an agent, or as a tool node in a workflow.

## Usage

In an agent, ask something like *"Where does Franklin Barbecue in Austin rank for bbq, and who wins instead?"*. The
model fills in the business and the keyword, and you choose the grid size in the tool settings.

In a workflow, run **Rank scan** on a schedule for each business and keyword, then send `json.top_3_share_pct` and
`json.report` to a sheet or a message. That is a weekly rank log.

To try it without spending points, run **Get scan** on `0c9127aaaa7c5dc9`, a public 3 x 3 scan.

## Credentials

The plugin needs one PinHeat API key (`ph_live_...`). It sends the key only to `https://pinheat.com/api/v1`. A scan
spends points from that account; the key can't change settings, buy points or delete anything.

## Connection requirements

The plugin connects to one host, `pinheat.com`, over HTTPS.

## Good to know

- A scan costs one point per grid point: 9 for 3 x 3, 25 for 5 x 5, 49 for 7 x 7, 81 for 9 x 9.
- Each point checks the top 100 Google Maps results. A point with no rank means the business isn't in them there.
- Business lookups are free and capped at 300 a day per account.
- When PinHeat refuses a request (wrong key, not enough points), the tool fails with PinHeat's own one-line reason.
- Without the plugin, the [free local rank checker](https://pinheat.com/free-google-maps-rank-checker) runs a small
  scan in the browser with no signup.

Full guide: [pinheat.com/docs/dify](https://pinheat.com/docs/dify). REST API: [pinheat.com/docs/api](https://pinheat.com/docs/api)

## About PinHeat

PinHeat is a Google Maps rank tracker (geo-grid) for agencies and local businesses: https://pinheat.com

- **White-label reports on every account, the free one included.** Your agency's name and logo go on the PDF and PNG of
  any scan and on the live page your client opens, in place of PinHeat's. That page's address stays pinheat.com.
  [White-label reports](https://pinheat.com/white-label-reports)
- **One-time packs, no subscription.** From $9 for 2,000 points, and points never expire. A 7×7 scan costs $0.14 to
  $0.22, depending on the pack. [Pricing](https://pinheat.com/pricing)
- **The same features on every pack:** grids from 3×3 to 15×15, ranks checked to #100, scheduled scans, CSV export,
  share links, API and MCP server.
- **Prospects:** up to 100 businesses in an area, with what each listing lacks, such as a website or reviews.
- **AI answers:** whether ChatGPT, Gemini and Google AI Mode name the business.
- **Free check without signup:** a 3×3 grid, 3 a day. [Free rank checker](https://pinheat.com/free-google-maps-rank-checker)

## Source and support

- Source: [github.com/pinheat/dify-pinheat](https://github.com/pinheat/dify-pinheat)
- Support: support@pinheat.com
- Privacy: [PRIVACY.md](https://github.com/pinheat/dify-pinheat/blob/main/PRIVACY.md)
