// Registers this website's read-only operations with the agent runtime.
// agent-manifest.json loads this module through "actions.module". Only the names in
// "actions.agentTools" become model tools, called website_<name>.
import { PartnerActions } from "./js/partner-actions.js";

/**
 * Registers every page action. All of them only read public data from this site's API.
 *
 * :param actions: The runtime registry facade with a register(definition) method.
 */
export function registerActions(actions) {
  for (const definition of PartnerActions.definitions()) {
    actions.register(definition);
  }
}
