// The read-only operations of the NAVIGUIDE partner site, shared by the page and the bridge.
import { PartnerApi } from "./partner-api.js";

/**
 * Describes each read the assistant can run. All of them only read public data.
 */
export class PartnerActions {
  /**
   * The action definitions, without the bridge-only fields.
   *
   * :return: A list of action definitions.
   */
  static definitions() {
    return [
      {
        name: "get_voyage_summary",
        description: "Read the Berry-Mappemonde official voyage summary: official departure date, official total distance in nautical miles, the distance computed by the NAVIGUIDE router and the gap, the number of legs, the first port and the last arrival. Call it before answering about the voyage as a whole.",
        effect: "read",
        inputSchema: { type: "object", properties: {}, additionalProperties: false },
        execute: () => PartnerApi.get("api/voyage/summary"),
      },
      {
        name: "list_voyage_legs",
        description: "Read the official voyage in order: landSegments[0] (Saint-Maur to La Rochelle, overland), then maritime legs, then landSegments[1] id leg-10 (La Rochelle to Saint-Maur, overland, not a sea leg). Maritime legs carry index, from and to, planned departure and arrival (UTC), days at sea, planned speed in knots, hold days, distance in nautical miles, EEZs crossed and marine protected areas near the route. Call it before answering about legs, ports, dates or distances.",
        effect: "read",
        inputSchema: { type: "object", properties: {}, additionalProperties: false },
        execute: () => PartnerApi.get("api/voyage/legs"),
      },
      {
        name: "get_voyage_leg",
        description: "Read one leg of the official voyage by its index from website_list_voyage_legs.",
        effect: "read",
        inputSchema: {
          type: "object",
          additionalProperties: false,
          required: ["index"],
          properties: {
            index: { type: "integer", minimum: 0, maximum: 100, description: "Leg index from website_list_voyage_legs." },
          },
        },
        execute: (args) => PartnerApi.get(`api/voyage/legs/${args.index}`),
      },
      {
        name: "find_eez_at",
        description: "Find the exclusive economic zone (Marine Regions v12) that contains a position, or say it is on the high seas. Use decimal degrees.",
        effect: "read",
        inputSchema: {
          type: "object",
          additionalProperties: false,
          required: ["lat", "lon"],
          properties: {
            lat: { type: "number", minimum: -90, maximum: 90, description: "Latitude in decimal degrees." },
            lon: { type: "number", minimum: -180, maximum: 180, description: "Longitude in decimal degrees." },
          },
        },
        execute: (args) => PartnerApi.get("api/eez/at", { lat: args.lat, lon: args.lon }),
      },
    ];
  }
}
