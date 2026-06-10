// =============================================================================
// AI LENS - Graph Data Science (run on Aura DS)
// Populates scores/communities/inferred links that the query packs read back.
// Run statements top to bottom. Safe to re-run (projections are dropped first).
// =============================================================================

// -----------------------------------------------------------------------------
// UC1 - Influence (PageRank over the ownership + influence network)
// -----------------------------------------------------------------------------
CALL gds.graph.exists('ownership') YIELD exists
WHERE exists CALL gds.graph.drop('ownership') YIELD graphName RETURN graphName;

CALL gds.graph.project(
  'ownership',
  ['Sponsor', 'Fund', 'Vehicle', 'Company', 'Person'],
  {
    MANAGES:         {orientation: 'NATURAL'},
    OWNS_PCT:        {orientation: 'NATURAL'},
    HOLDS_PCT:       {orientation: 'NATURAL'},
    PARTICIPATES_IN: {orientation: 'NATURAL'},
    INFLUENCES:      {orientation: 'NATURAL'},
    DIRECTOR_OF:     {orientation: 'NATURAL'}
  }
);

// influenceScore = PageRank over who controls/influences whom
CALL gds.pageRank.write('ownership', {
  writeProperty: 'influenceScore',
  maxIterations: 30,
  dampingFactor: 0.85
}) YIELD nodePropertiesWritten, ranIterations
RETURN nodePropertiesWritten, ranIterations;

// betweenness = bridges / non-obvious connectors in the network
CALL gds.betweenness.write('ownership', {writeProperty: 'betweenness'})
YIELD nodePropertiesWritten RETURN nodePropertiesWritten;


// -----------------------------------------------------------------------------
// UC1 - Sponsor ecosystems (Louvain over the co-investment network, undirected)
// -----------------------------------------------------------------------------
CALL gds.graph.exists('coinvest') YIELD exists
WHERE exists CALL gds.graph.drop('coinvest') YIELD graphName RETURN graphName;

CALL gds.graph.project(
  'coinvest',
  'Sponsor',
  {CO_INVESTS_WITH: {orientation: 'UNDIRECTED', properties: 'deals'}}
);

CALL gds.louvain.write('coinvest', {
  writeProperty: 'communityId',
  relationshipWeightProperty: 'deals'
}) YIELD communityCount, modularity
RETURN communityCount, modularity;


// -----------------------------------------------------------------------------
// UC1 - Inferred / missing relationships (Node Similarity)
// Sponsors that share portfolio companies but are not yet linked -> SIMILAR_TO.
// Uses a Cypher projection to derive Sponsor -> Company investment edges.
// -----------------------------------------------------------------------------
CALL gds.graph.exists('invest') YIELD exists
WHERE exists CALL gds.graph.drop('invest') YIELD graphName RETURN graphName;

CALL gds.graph.project.cypher(
  'invest',
  'MATCH (n) WHERE n:Sponsor OR n:Company RETURN id(n) AS id, labels(n) AS labels',
  'MATCH (s:Sponsor)-[:MANAGES]->(:Fund)-[:OWNS_PCT]->(c:Company)
   RETURN id(s) AS source, id(c) AS target
   UNION
   MATCH (s:Sponsor)-[:PARTICIPATES_IN]->(:Vehicle)-[:HOLDS_PCT]->(c:Company)
   RETURN id(s) AS source, id(c) AS target'
);

// Write SIMILAR_TO edges (top 3 per sponsor) with a similarity score.
CALL gds.nodeSimilarity.write('invest', {
  writeRelationshipType: 'SIMILAR_TO',
  writeProperty: 'score',
  topK: 3
}) YIELD nodesCompared, relationshipsWritten
RETURN nodesCompared, relationshipsWritten;


// -----------------------------------------------------------------------------
// UC2 - Exposure network (Legal entities via guarantees + parent-of)
// -----------------------------------------------------------------------------
CALL gds.graph.exists('exposure') YIELD exists
WHERE exists CALL gds.graph.drop('exposure') YIELD graphName RETURN graphName;

CALL gds.graph.project(
  'exposure',
  'LegalEntity',
  {
    GUARANTEES: {orientation: 'NATURAL', properties: {amount_m: {defaultValue: 1.0}}},
    PARENT_OF:  {orientation: 'NATURAL', properties: {amount_m: {defaultValue: 1.0}}}
  }
);

// riskScore = exposure-weighted PageRank (importance by connectivity + size)
CALL gds.pageRank.write('exposure', {
  writeProperty: 'riskScore',
  relationshipWeightProperty: 'amount_m',
  maxIterations: 30
}) YIELD nodePropertiesWritten RETURN nodePropertiesWritten;


// -----------------------------------------------------------------------------
// UC2 - Emergent enterprise groupings (Louvain, undirected exposure graph)
// -----------------------------------------------------------------------------
CALL gds.graph.exists('exposure_u') YIELD exists
WHERE exists CALL gds.graph.drop('exposure_u') YIELD graphName RETURN graphName;

CALL gds.graph.project(
  'exposure_u',
  'LegalEntity',
  {
    GUARANTEES: {orientation: 'UNDIRECTED'},
    PARENT_OF:  {orientation: 'UNDIRECTED'}
  }
);

CALL gds.louvain.write('exposure_u', {writeProperty: 'exposureCommunity'})
YIELD communityCount, modularity
RETURN communityCount, modularity;

// -----------------------------------------------------------------------------
// Tidy up in-memory projections (scores remain written on the nodes/rels).
// -----------------------------------------------------------------------------
CALL gds.graph.drop('ownership', false) YIELD graphName RETURN graphName;
CALL gds.graph.drop('coinvest', false)  YIELD graphName RETURN graphName;
CALL gds.graph.drop('invest', false)    YIELD graphName RETURN graphName;
CALL gds.graph.drop('exposure', false)  YIELD graphName RETURN graphName;
CALL gds.graph.drop('exposure_u', false) YIELD graphName RETURN graphName;
