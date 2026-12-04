// Read-only client for this partner's own API, served on the same origin as the page.
// Used by site-actions.js (on the page) and bridge/bridge-actions.js (in the bridge frame).

/**
 * Calls the partner API with GET and returns its JSON.
 */
export class PartnerApi {
  /**
   * The site root: this file lives in js/.
   */
  static ROOT = new URL("../", import.meta.url);

  /**
   * GET one API path.
   *
   * :param path: Path under the site root, such as "api/voyage/summary".
   * :param params: Query parameters.
   * :return: A promise of the JSON body, or {ok: false, reason} for a 4xx answer.
   * :raises Error: When the server cannot be reached or answers 5xx.
   */
  static async get(path, params = {}) {
    const url = new URL(path, PartnerApi.ROOT);
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null && value !== "") {
        url.searchParams.set(key, String(value));
      }
    }
    const response = await fetch(url, { headers: { Accept: "application/json" } });
    if (response.status >= 400 && response.status < 500) {
      const body = await response.json().catch(() => ({}));
      return { ok: false, reason: body.detail ? String(body.detail) : `The API answered ${response.status}.` };
    }
    if (!response.ok) {
      throw new Error(`The API answered ${response.status}.`);
    }
    return response.json();
  }
}
