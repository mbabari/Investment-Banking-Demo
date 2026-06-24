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

## Spotlight: Kenya → Mauritius cross-border exposure (UC2)

A short, high-impact story for the UC2 perspective. It shows a guarantee that crosses
**both** a national border **and** a formal enterprise boundary, ending on the single
highest-risk entity in the book — exactly the "hidden exposure pathway" the AI lens is for.

The cast (all synthetic):

| Entity | Name | Country | Enterprise | riskScore | exposureCommunity |
|--------|------|---------|------------|----------:|------------------:|
| `LE0237` | CO118 Holdings KE | **Kenya** | EN005 (Garcia Group) | 0.882 | 235 |
| `LE0209` | CO103 Holdings MU | **Mauritius** | EN006 (Farmer Group) | **1.778** | 235 |

`LE0237` **guarantees** `LE0209` for **$122.1m**. Two different enterprises, two
jurisdictions, but the AI lens already put both in the same exposure community (235).

### Steps

1. **Open the UC2 perspective** (LegalEntity sized by `riskScore`, coloured by `exposureCommunity`).

2. **Show the guarantee edge.** Run this search phrase / Cypher:

   ```cypher
   MATCH p = (ke:LegalEntity {id:'LE0237'})-[:GUARANTEES]->(mu:LegalEntity {id:'LE0209'})
   RETURN p;
   ```

   Point out the direction (Kenya supports Mauritius) and the `amount_m` on the edge.

3. **Reveal it crosses enterprise boundaries.** Expand both ends to their enterprise and country:

   ```cypher
   MATCH (ke:LegalEntity {id:'LE0237'})-[:GUARANTEES]->(mu:LegalEntity {id:'LE0209'})
   OPTIONAL MATCH (ke)-[:PART_OF]->(eke:Enterprise), (ke)-[:INCORPORATED_IN]->(cke:Country)
   OPTIONAL MATCH (mu)-[:PART_OF]->(emu:Enterprise), (mu)-[:INCORPORATED_IN]->(cmu:Country)
   RETURN ke, mu, eke, emu, cke, cmu;
   ```

   "Garcia Group is guaranteeing Farmer Group — two clients on paper, one exposure in reality."

4. **Turn on the AI lens.** With LegalEntity **sized by `riskScore`**, `LE0209` balloons —
   it is the highest-scoring entity in the dataset (1.778). Colour by `exposureCommunity`
   and both nodes share community **235**: the lens already grouped them before anyone
   drew the guarantee.

5. **Show the wider risk cluster** they belong to (the hidden grouping that spans enterprises):

   ```cypher
   MATCH (l:LegalEntity {exposureCommunity:235})
   OPTIONAL MATCH (l)-[:PART_OF]->(e:Enterprise)
   OPTIONAL MATCH (l)-[:INCORPORATED_IN]->(c:Country)
   RETURN l, e, c;
   ```

**Punchline:** a boundary-by-boundary review treats LE0237 and LE0209 as unrelated entities
in separate clients. The graph shows a direct $122m guarantee across the Kenya–Mauritius
corridor, and the AI lens had already flagged both as the same systemic-risk cluster.
