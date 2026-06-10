import neo4j, { Driver } from "neo4j-driver";

let driver: Driver | undefined;

export function getDriver(): Driver {
  if (!driver) {
    const uri = process.env.NEO4J_URI;
    const user = process.env.NEO4J_USERNAME;
    const password = process.env.NEO4J_PASSWORD;
    if (!uri || !user || !password) {
      throw new Error(
        "Missing NEO4J_URI / NEO4J_USERNAME / NEO4J_PASSWORD environment variables"
      );
    }
    driver = neo4j.driver(uri, neo4j.auth.basic(user, password), {
      disableLosslessIntegers: true,
    });
  }
  return driver;
}

export const DATABASE = process.env.NEO4J_DATABASE || "neo4j";
