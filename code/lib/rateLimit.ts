type Bucket = {
  tokens: number;
  lastRefill: number;
};

const buckets = new Map<string, Bucket>();

export type RateLimitOpts = {
  rate: number; // tokens per second
  burst: number;
};

export type RateLimitResult = {
  ok: boolean;
  limit: number;
  remaining: number;
  retryAfter: number;
};

export function ipFromRequest(req: Request): string {
  const forwarded = req.headers.get("x-forwarded-for");
  if (forwarded) return forwarded.split(",")[0]?.trim() || "127.0.0.1";
  return req.headers.get("x-real-ip")?.trim() || "127.0.0.1";
}

export function limit(key: string, opts: RateLimitOpts): RateLimitResult {
  const now = Date.now() / 1000;
  const existing = buckets.get(key) ?? { tokens: opts.burst, lastRefill: now };
  const elapsed = Math.max(0, now - existing.lastRefill);
  const refilled = Math.min(opts.burst, existing.tokens + elapsed * opts.rate);

  if (refilled < 1) {
    const retryAfter = Math.ceil((1 - refilled) / Math.max(opts.rate, 0.001));
    buckets.set(key, { tokens: refilled, lastRefill: now });
    return { ok: false, limit: opts.burst, remaining: 0, retryAfter };
  }

  const remaining = refilled - 1;
  buckets.set(key, { tokens: remaining, lastRefill: now });
  return { ok: true, limit: opts.burst, remaining: Math.floor(remaining), retryAfter: 0 };
}

export function withRateLimit(
  handler: (req: Request) => Promise<Response>,
  config: { bucket: string; opts: RateLimitOpts; maxBytes?: number }
): (req: Request) => Promise<Response> {
  return async (req: Request) => {
    const rl = limit(`${config.bucket}:${ipFromRequest(req)}`, config.opts);
    if (!rl.ok) {
      return new Response(
        JSON.stringify({ error: "rate_limited", retryAfter: rl.retryAfter }),
        {
          status: 429,
          headers: {
            "Content-Type": "application/json",
            "Retry-After": String(rl.retryAfter),
            "X-RateLimit-Limit": String(rl.limit),
            "X-RateLimit-Remaining": String(rl.remaining),
          },
        }
      );
    }
    if (config.maxBytes) {
      const len = Number(req.headers.get("content-length") || "0");
      if (len > config.maxBytes) {
        return new Response(JSON.stringify({ error: "payload too large" }), {
          status: 413,
          headers: { "Content-Type": "application/json" },
        });
      }
    }
    return handler(req);
  };
}
