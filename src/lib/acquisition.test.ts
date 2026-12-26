
import assert from "node:assert/strict";
import {
  ACQUISITION_MAX_AGE_MS,
  acquisitionAtSignup,
  acquisitionCookieHeader,
  acquisitionEventProperties,
  mergeAcquisition,
  normalizeReferrer,
  observeAcquisition,
  readAcquisitionCookie,
  validateAcquisition,
} from "./acquisition";
import { test } from "node:test";

const now = Date.parse(`2026-10-14T10:00:00.000Z`);

const testOptions = {
  internalDomains: [`kumose.cc`],
  cookieDomain: `kumose.cc`,
};

const observe = (referrer: string, time = now) =>
    observeAcquisition({
      referrer,
      hasCampaign: false,
      surface: `website`,
      captureMethod: `browser`,
      now: time,
      internalDomains: testOptions.internalDomains,
    });

const google = mergeAcquisition(
    undefined,
    observe(`https://WWW.Google.com./search?q=private#fragment`),
    now,
);

for (const [input, expected] of [
  [`https://www.kumose.cc/docs`, { kind: `unknown`, unknownReason: `internal_only` }],
  [`https://console.kumose.cc/login`, { kind: `unknown`, unknownReason: `internal_only` }],
  [
    `https://WWW.Google.com./search?q=secret`,
    {
      kind: `external_referrer`,
      referrerHost: `google.com`,
      referrerDomain: `google.com`,
    },
  ],
  [
    `https://news.example.co.uk/a`,
    {
      kind: `external_referrer`,
      referrerHost: `news.example.co.uk`,
      referrerDomain: `example.co.uk`,
    },
  ],
  [
    `https://team.github.io/a`,
    {
      kind: `external_referrer`,
      referrerHost: `team.github.io`,
      referrerDomain: `team.github.io`,
    },
  ],
  [
    `https://kumose.cc.evil.com`,
    {
      kind: `external_referrer`,
      referrerHost: `kumose.cc.evil.com`,
      referrerDomain: `evil.com`,
    },
  ],
  [`https://accounts.google.com/`, { kind: `unknown`, unknownReason: `auth_only` }],
  [`https://github.com/login/oauth/authorize`, { kind: `unknown`, unknownReason: `auth_only` }],
  [
    `https://github.com/kumo-group/docs-ui`,
    {
      kind: `external_referrer`,
      referrerHost: `github.com`,
      referrerDomain: `github.com`,
    },
  ],
  [`android-app://com.example.app`, { kind: `app_referrer` }],
  ...[
    `javascript:alert(1)`,
    `https://localhost/`,
    `https://127.0.0.1/a`,
    `https://user:pass@example.com`,
    `not a url`,
    `x`.repeat(2049),
  ].map((input) => [input, { kind: `unknown`, unknownReason: `invalid_input` }] as const),
] as const) {
  test(`normalizes referrer ${input.slice(0, 80)}`, () =>
      assert.deepEqual(normalizeReferrer(input, testOptions), expected));
}

test(`only observed browser emptiness establishes direct; campaigns never infer websites`, () => {
  assert.equal(observe(``).kind, `direct`);

  assert.equal(
      observeAcquisition({
        referrer: ``,
        hasCampaign: false,
        surface: `console`,
        captureMethod: `request_header`,
        now,
      }).kind,
      `unknown`,
  );

  const campaign = observeAcquisition({
    referrer: ``,
    hasCampaign: true,
    surface: `docs`,
    captureMethod: `browser`,
    now,
  });

  assert.equal(campaign.kind, `campaign_only`);
  assert.equal(campaign.referrerDomain, undefined);
});

test(`an organic return replaces the latest external touch without changing first or expiry`, () => {
  const first = mergeAcquisition(
      undefined,
      observe(`https://chatgpt.com/`, now - 86400000),
      now - 86400000,
  );

  const returned = mergeAcquisition(
      first,
      observe(`https://google.com/`),
      now,
  );

  assert.equal(first.firstObserved.referrerDomain, `chatgpt.com`);
  assert.equal(returned.lastNonDirect?.referrerDomain, `google.com`);
  assert.equal(returned.capturedAt, first.capturedAt);
  assert.equal(returned.expiresAt, first.expiresAt);

  for (const referrer of [
    ``,
    `https://console.kumose.cc`,
    `https://accounts.google.com`,
  ]) {
    assert.deepEqual(
        mergeAcquisition(
            returned,
            observe(referrer, now + 1000),
            now + 1000,
            testOptions,
        ),
        returned,
    );
  }

  assert.deepEqual(
      mergeAcquisition(returned, first.firstObserved, now, testOptions),
      returned,
  );
});

test(`the fixed window expires and malformed, future or forged domains are rejected`, () => {
  assert.equal(
      validateAcquisition(google, now + ACQUISITION_MAX_AGE_MS, testOptions),
      undefined,
  );

  assert.equal(
      validateAcquisition(
          {
            ...google,
            expiresAt: new Date(
                now + ACQUISITION_MAX_AGE_MS + 1,
            ).toISOString(),
          },
          now,
      ),
      undefined,
  );

  assert.equal(validateAcquisition(google, now - 1), undefined);

  assert.equal(
      validateAcquisition(
          {
            ...google,
            firstObserved: {
              ...google.firstObserved,
              referrerDomain: `chatgpt.com`,
            },
          },
          now,
      ),
      undefined,
  );

  assert.equal(
      validateAcquisition(
          {
            ...google,
            firstObserved: {
              ...google.firstObserved,
              referrerHost: `console.kumose.cc`,
              referrerDomain: `kumose.cc`,
            },
          },
          now,
          testOptions,
      ),
      undefined,
  );

  assert.equal(
      validateAcquisition({ firstObserved: google.firstObserved }, now),
      undefined,
  );

  const renewed = mergeAcquisition(
      google,
      observe(`https://bing.com`, now + ACQUISITION_MAX_AGE_MS),
      now + ACQUISITION_MAX_AGE_MS,
      testOptions,
  );

  assert.equal(renewed.firstObserved.referrerDomain, `bing.com`);
});

test(`cookie round-trip is bounded, unambiguous and production-domain scoped`, () => {
  const header = acquisitionCookieHeader(
      google,
      `www.kumose.cc`,
      now,
      testOptions,
  )!;

  assert.ok(header.includes(`Domain=kumose.cc; Secure`));
  assert.ok(!header.includes(`private`));

  const cookie = header.split(`;`)[0]!;

  assert.deepEqual(readAcquisitionCookie(cookie, now, testOptions), google);
  assert.equal(
      readAcquisitionCookie(`${cookie}; ${cookie}`, now, testOptions),
      undefined,
  );
  assert.equal(
      readAcquisitionCookie(`kumo_acquisition=%invalid`, now, testOptions),
      undefined,
  );
  assert.equal(
      readAcquisitionCookie(
          `kumo_acquisition=${`x`.repeat(2501)}`,
          now,
          testOptions,
      ),
      undefined,
  );

  assert.ok(
      !acquisitionCookieHeader(
          google,
          `kumose.cc.example.com`,
          now,
          testOptions,
      )!.includes(`Domain=`),
  );

  assert.ok(
      !acquisitionCookieHeader(
          google,
          `localhost`,
          now,
          testOptions,
      )!.includes(`Domain=`),
  );

  assert.ok(
      acquisitionCookieHeader(
          undefined,
          `console.kumose.cc`,
          now,
          testOptions,
      )!.includes(`Max-Age=0`),
  );
});

test(`event-time snapshots exclude raw URLs, queries and campaign labels`, () => {
  const properties = acquisitionEventProperties(google);

  assert.equal(
      properties[`acquisition-first-referrer-domain`],
      `google.com`,
  );
  assert.equal(properties[`acquisition_schema_version`], 2);
  assert.ok(!JSON.stringify(properties).includes(`private`));

  const unavailable = acquisitionAtSignup(google, false, `console`);

  assert.equal(unavailable.firstObserved.kind, `unknown`);
  assert.equal(unavailable.firstObserved.unknownReason, `unavailable`);
  assert.equal(unavailable.firstObserved.referrerDomain, undefined);
});
