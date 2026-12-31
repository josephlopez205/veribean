// Average cost per lot of three ways to work, from the test rates and the assumptions.
export function rates(E) {
  const L = E.by_level, U = E.unfamiliar_overall, m = (k, w) => (L["0.00"][w][k] + L["0.02"][w][k]) / 2;
  return { ok: m("accept", "tool"), okHand: m("accept", "expert_full_sample"), miss: (L["0.10"].tool.accept + L["0.20"].tool.accept) / 2, missNew: (U["0.10"].accepted + U["0.20"].accepted) / 2,
    flagGood: (L["0.00"].flagged + L["0.02"].flagged) / 2, flagBad: (L["0.10"].flagged + L["0.20"].flagged) / 2 };
}
export function costs(a, r) {
  const hand = a.expert_cost_per_hour / a.grains_per_hour_by_hand * a.grains_checked_now, bad = Math.min(1, a.contaminated_share), good = 1 - bad, u = a.unfamiliar_share_of_contaminated, slip = Math.min(1, a.expert_miss_share || 0);
  const tool = { time: hand * (good * r.flagGood + bad * r.flagBad) + a.running_cost_per_lot, held: good * (1 - r.ok) * a.false_alarm_cost, missed: bad * ((1 - u) * r.miss + u * r.missNew) * a.missed_lot_cost };
  const byHand = { time: hand, held: good * (1 - r.okHand) * a.false_alarm_cost, missed: bad * slip * a.missed_lot_cost }, none = { time: 0, held: 0, missed: bad * a.missed_lot_cost };
  const sum = o => o.time + o.held + o.missed; for (const o of [tool, byHand, none]) o.total = sum(o);
  const fixed = byHand.time + byHand.missed - tool.time - tool.missed;
  return { tool, byHand, none, net: byHand.total - tool.total, breakEven: fixed / (good * (r.okHand - r.ok)) };
}
