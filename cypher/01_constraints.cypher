// Uniqueness constraints (also create backing indexes) for fast MERGE on load.

CREATE CONSTRAINT sponsor_id IF NOT EXISTS FOR (n:Sponsor)      REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT fund_id IF NOT EXISTS    FOR (n:Fund)         REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT vehicle_id IF NOT EXISTS FOR (n:Vehicle)      REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT company_id IF NOT EXISTS FOR (n:Company)      REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT person_id IF NOT EXISTS  FOR (n:Person)       REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT le_id IF NOT EXISTS      FOR (n:LegalEntity)  REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT country_code IF NOT EXISTS FOR (n:Country)    REQUIRE n.code IS UNIQUE;
CREATE CONSTRAINT enterprise_id IF NOT EXISTS FOR (n:Enterprise) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT segment_id IF NOT EXISTS FOR (n:Segment)      REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT facility_id IF NOT EXISTS FOR (n:Facility)    REQUIRE n.id IS UNIQUE;
