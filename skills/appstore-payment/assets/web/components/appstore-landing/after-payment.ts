"use client";

import { useCallback } from "react";
import { useTracking } from "@koonei/tracking/next";
// ↓ The project's locale-aware router (next-intl createNavigation); next/navigation's if it has none.
import { useRouter } from "@/i18n/navigation";
import { THANK_YOU_PATH } from "./constants";

/**
 * What happens once a payment from the landing is paid, from the wallet sheet or the checkout
 * page alike: report the browser copy of the purchase, then open the thank-you page.
 *
 * The browser `purchase` (or `start_trial` for a trial: @koonei/tracking picks it from the
 * payment) must fire exactly once per payment. If the project's thank-you page already reports
 * it (look for `purchase(` or `<TrackPurchase` there), delete the `purchase` call here.
 * Anything the project does after its other checkouts (saving the paid payment for an upsell or
 * welcome page, e.g. `rememberPurchase` / `savePaid`) belongs here too, so both paths do it.
 */
export function useAfterPayment() {
  const router = useRouter();
  const { purchase } = useTracking();
  return useCallback(
    (paymentId: string) => {
      void purchase({ paymentId });
      router.push(`${THANK_YOU_PATH}?payment=${encodeURIComponent(paymentId)}`);
    },
    [router, purchase],
  );
}
