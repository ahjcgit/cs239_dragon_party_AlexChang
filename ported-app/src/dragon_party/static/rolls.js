// Presentation only: outcomes come from the trusted roll audit, never new dice.
function rollOutcome(check) {
  const total = Number(check.total), dc = Number(check.dc);
  if (!Number.isFinite(total) || !Number.isFinite(dc)) return '';
  const success = check.success === true;
  return `<span class="roll-outcome ${success ? 'roll-success' : 'roll-failure'}">${success ? 'SUCCESS' : 'FAILURE'} — ${total} ${success ? '≥' : '<'} DC ${dc} (${success ? 'met DC' : 'below DC'})</span>`;
}
