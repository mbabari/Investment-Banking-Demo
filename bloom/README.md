# Bloom / Browser visual story

Two perspectives drive the live demo. `perspectives.json` is a reference config
(categories, styling rules and ready-to-run search phrases). You can either set
the two perspectives up quickly in Bloom by hand using the values below, or just
paste the Cypher search phrases into Neo4j Browser.

## Open the visualization

1. From the [Aura console](https://console.neo4j.io), open your instance and click **Explore** (Bloom) or **Query** (Browser).
2. Make sure the data is loaded (`python scripts/load_to_aura.py`).

## Perspective 1 - UC1 Ownership & Influence

Categories (label -> colour / caption):

| Label | Colour | Caption |
|-------|--------|---------|
| Sponsor | orange `#E8743B` | name |
| Fund | green `#19A979` | name |
| Vehicle | purple `#945ECF` | name |
| Company | blue `#1F77B4` | name |
| Person | magenta `#BF399E` | name |

Rule-based styling to make the AI lens visible:
- **Sponsor size** -> scale by `influenceScore`
- **Sponsor colour** -> by `communityId` (reveals the 5 sponsor ecosystems)
- Style `SIMILAR_TO` relationships dashed (these are the AI-inferred links)

## Perspective 2 - UC2 Cross-Border Enterprise & Exposure

| Label | Colour | Caption |
|-------|--------|---------|
| Enterprise | orange `#E8743B` | name |
| LegalEntity | blue `#1F77B4` | id |
| Country | green `#19A979` | name |
| Segment | purple `#945ECF` | name |
| Facility | red `#D62728` | type |

Rule-based styling:
- **LegalEntity size** -> scale by `riskScore`
- **LegalEntity colour** -> by `exposureCommunity` (emergent groupings)

## Suggested demo flow

1. **UC1 - start simple:** run "Show ownership of a company" (`CO001`) - direct owners.
2. **Go indirect:** "Sponsor neighbourhood (2 hops)" then "Sponsors sharing a portfolio company" - the many-to-many, multi-role story.
3. **Turn on the AI lens:** colour sponsors by `communityId` (ecosystems) and show "Inferred (missing) sponsor relationships" (`SIMILAR_TO`).
4. **Switch to UC2:** "Enterprise across jurisdictions" (`EN001`), then "Multiple segment views of one enterprise" to show different lenses over the same data.
5. **Risk:** "Guarantee exposure cascade" and "Hidden exposure pathway between two entities", then size entities by `riskScore`.

All search phrases (with parameters) are in `perspectives.json`.
