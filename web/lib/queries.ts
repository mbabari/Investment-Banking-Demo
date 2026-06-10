// Triple-style queries (source)-[rel]->(target). The API route dedupes nodes
// and relationships and converts them to NVL format.

export const UC1_QUERY = `
MATCH (a:Sponsor)-[r:MANAGES|CO_INVESTS_WITH|PARTICIPATES_IN|INFLUENCES]->(b)
RETURN a AS s, r AS r, b AS t
UNION
MATCH (a:Fund)-[r:OWNS_PCT]->(b:Company)
RETURN a AS s, r AS r, b AS t
UNION
MATCH (a:Vehicle)-[r:HOLDS_PCT]->(b:Company)
RETURN a AS s, r AS r, b AS t
`;

export const UC1_LENS_EXTRA = `
UNION
MATCH (a:Sponsor)-[r:SIMILAR_TO]->(b:Sponsor)
RETURN a AS s, r AS r, b AS t
`;

export const UC2_QUERY = `
MATCH (e:Enterprise)<-[r:PART_OF]-(l:LegalEntity)
WHERE e.id IN $enterprises
RETURN e AS s, r AS r, l AS t
UNION
MATCH (e:Enterprise)<-[:PART_OF]-(l:LegalEntity)-[r:INCORPORATED_IN]->(c:Country)
WHERE e.id IN $enterprises
RETURN l AS s, r AS r, c AS t
UNION
MATCH (e:Enterprise)<-[:PART_OF]-(l:LegalEntity)-[r:GUARANTEES]->(l2:LegalEntity)
WHERE e.id IN $enterprises
RETURN l AS s, r AS r, l2 AS t
UNION
MATCH (e:Enterprise)<-[:PART_OF]-(l:LegalEntity)-[r:PARENT_OF]->(l2:LegalEntity)
WHERE e.id IN $enterprises
RETURN l AS s, r AS r, l2 AS t
`;

export const DEFAULT_ENTERPRISES = ["EN001", "EN002", "EN003", "EN004"];

// Colour palette per node label (used when the AI lens is OFF).
export const LABEL_COLORS: Record<string, string> = {
  Sponsor: "#E8743B",
  Fund: "#19A979",
  Vehicle: "#945ECF",
  Company: "#1F77B4",
  Person: "#BF399E",
  Enterprise: "#E8743B",
  LegalEntity: "#1F77B4",
  Country: "#19A979",
  Segment: "#945ECF",
  Facility: "#D62728",
};

// Distinct colours cycled through for community-based colouring (lens ON).
export const COMMUNITY_PALETTE = [
  "#E8743B", "#19A979", "#945ECF", "#1F77B4", "#BF399E",
  "#D62728", "#12A2A8", "#F2B701", "#6F4E7C", "#0FB5AE",
];
