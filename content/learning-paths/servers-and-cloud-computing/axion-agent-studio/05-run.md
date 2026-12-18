---
title: Submit and verify a checkout change
description: Run the supported business request and compare the validated checkout with its original behavior.
weight: 6
layout: learningpathall
---

## Inspect the starting shop

After deploying the workers, inspect the storefront app:

1. Select **Shop preview** before starting a run. 
2. Change basket quantities and note the original subtotal, shipping, and total. 
3. Return to **Overview** to submit a change to the prepared shop.
4. Paste the following request into the request field and select **Run live agents**:

   ```text
   Apply a 15% discount when the original cart subtotal is $80 or more. Give free shipping when the original subtotal is $120 or more; otherwise charge $7.99 for nonempty carts. Keep empty-cart totals zero. Calculate monetary values in integer cents, rounding the discount down.

   Show the original subtotal, Savings, promotion status, delivery charge and final total using the backend quote. Update these values when basket quantities change, preserving the existing checkout interface and quote integration.

   Verify one cent below, exactly at and one cent above both thresholds, empty carts, multiple products and quantities, and rounding.
   ```

Watch the architecture highlight the active stages. The backend and frontend run together. Quality assurance (QA) starts after frontend and backend builds because it needs their combined result. Validation follows QA. The manager remains responsible for dispatch and status throughout the run.

Only one workflow runs at a time. A busy service rejects another submission rather than creating an unbounded queue.

## Check the result before opening the preview

Look for a passed run, zero failed checks, and an updated shop link. Inspect the plan and generated-file evidence. The expected outputs are `pricing.py`, the assembled `checkout.html`, and `qa_tests.py`.

For this policy, the independent validator constructs the following monetary checks:

| Original subtotal | Discount | Shipping | Final total |
| --- | --- | --- | --- |
| Empty cart | $0.00 | $0.00 | $0.00 |
| $79.99 | $0.00 | $7.99 | $87.98 |
| $80.00 | $12.00 | $7.99 | $75.99 |
| $80.01 | $12.00 | $7.99 | $76.00 |
| $119.99 | $17.99 | $7.99 | $109.99 |
| $120.00 | $18.00 | $0.00 | $102.00 |
| $120.01 | $18.00 | $0.00 | $102.01 |

Both thresholds use the original subtotal. The discount calculation uses integer division: `subtotal_cents * 15 // 100`. This rounds down to whole cents. Boundary checks use synthetic catalog items, so you don't need to find a real shop basket worth exactly $79.99.

The protected acceptance checks are maintained separately from generated pricing code. The validation run for the prompt reported 14 passing result groups. The groups included 12 monetary cases, one checkout HTML contract check, and one supplemental QA test group. The QA group contained two generated test methods.

## Compare the updated shop

To compare the updated shop:

1. Open **Shop preview** for the passed run. 
2. Clear the basket and add two **Everyday Totes**. 
3. Increase the quantity to three, then four, to cross the discount and free-shipping thresholds. 
4. Check the **Savings** row, promotion status, delivery charge, and final total at each quantity. The updated totals should be $71.99, $89.59, and $108.80, respectively. 
5. Empty the basket again and check that all monetary values return to zero.
6. For a mixed basket, add one **Focus Headphones** and one **Everyday Tote**. The $121.00 subtotal should give $18.15 in savings and free shipping. Compare the updated total of $102.85 with the original total of $128.99.

Use the updated link inside the dashboard shop view. The preview HTML communicates with its parent through a constrained message interface. 

## Inspect the run evidence

Copy the value of `run` from the dashboard URL, then set it in your original deployment terminal. Keep the port-forward terminal running. These calls save evidence for the existing run and don't start another inference request:

```bash
cd "$LP_WORKDIR"
export RUN_ID="your-run-id"
mkdir -p review-evidence
curl --fail --silent --show-error \
  "http://127.0.0.1:8090/api/runs/$RUN_ID" -o review-evidence/run.json
curl --fail --silent --show-error \
  "http://127.0.0.1:8090/api/runs/$RUN_ID/artifacts" -o review-evidence/artifacts.json
curl --fail --silent --show-error \
  "http://127.0.0.1:8090/api/runs/$RUN_ID/metrics" -o review-evidence/metrics.json
python3 -m json.tool review-evidence/run.json
```

Confirm `mode` is `live`, `status` is `passed`, `tests.failed` is zero, and `preview_url` is populated. In `policy`, check that `discount_percent` is `15`, `discount_threshold_cents` is `8000`, `free_shipping_threshold_cents` is `12000`, and `base_shipping_cents` is `799`. Use these fields and the test results to verify the run.

If the request is rejected as unsupported, keep it within the existing pricing and display contract. If checks still fail after the repair round, the updated preview stays unavailable. Inspect the recorded failure. 

## What you've accomplished and what's next

You've checked the generated policy against independent monetary expectations and tested the updated checkout manually. 

Next, you'll interpret the CPU usage and understand isolation boundaries. 
