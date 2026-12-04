// The reads this site shares with other agent sites, through its action bridge.
// They return only public data, the same as the page and the API show, so every site
// may call them. This site shares no write.
import { PartnerActions } from "../js/partner-actions.js";

/**
 * Register the shared reads for callers on any origin.
 *
 * :param actions: The runtime registry facade with a register(definition) method.
 */
export function registerActions(actions) {
  for (const definition of PartnerActions.definitions()) {
    actions.register({ ...definition, availability: "bridge", callerOrigins: ["*"] });
  }
}
