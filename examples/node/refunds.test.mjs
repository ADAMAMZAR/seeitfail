import assert from "node:assert/strict";
import { test } from "node:test";

import { RefundError, refund } from "./refunds.mjs";

test("a refund needs approval", () => {
  assert.throws(() => refund(500, 1000, false), RefundError);
});

test("a refund cannot exceed the payment", () => {
  assert.throws(() => refund(1500, 1000, true), RefundError);
});
