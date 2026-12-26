
/**
 * Client-side analytics event helpers.
 *
 * Events are dispatched as DOM CustomEvents so each application can connect
 * them to its own analytics provider without coupling this package to a
 * specific SDK or tag manager.
 */

/** The public site zones tracked under one analytics property. */
export type SiteSection = "website" | "blog" | "docs";

export type CtaClickPayload = {
  /** Visible label of the CTA, e.g. "Try Kumo". */
  cta_text: string;
  /** Where the CTA lives, e.g. "blog_post_footer", "navbar", "hero". */
  cta_location: string;
  /** Resolved destination href. */
  cta_destination: string;
  /** Overrides the page-level site_section for this event if provided. */
  section?: SiteSection;
};

/**
 * DOM event dispatched on document for every CTA click.
 *
 * Applications can subscribe to this event and forward it to their own
 * analytics provider. This package does not load or depend on an analytics
 * SDK, tag manager, or tracking pixel.
 */
export const CTA_CLICK_EVENT = "prisma_cta_click";

/**
 * Records a CTA click by dispatching a DOM event.
 *
 * Safe no-op during SSR.
 */
export function trackCTA(payload: CtaClickPayload): void {
  if (typeof document === "undefined" || typeof CustomEvent !== "function") {
    return;
  }

  document.dispatchEvent(
      new CustomEvent<CtaClickPayload>(CTA_CLICK_EVENT, { detail: payload }),
  );
}

/**
 * Subscribes to CTA clicks announced by trackCTA.
 *
 * Returns an unsubscribe function. Safe no-op during SSR.
 */
export function onCtaClick(
    onClick: (payload: CtaClickPayload) => void,
): () => void {
  if (typeof document === "undefined") {
    return () => {};
  }

  const handler = (event: Event) => {
    const detail = (event as CustomEvent<CtaClickPayload>).detail;
    if (detail?.cta_location) {
      onClick(detail);
    }
  };

  document.addEventListener(CTA_CLICK_EVENT, handler);
  return () => document.removeEventListener(CTA_CLICK_EVENT, handler);
}
