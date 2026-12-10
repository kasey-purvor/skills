# Testing

> Choose the tests that protect what this project promises. Authentication and tenant isolation need negative cases wherever those protections apply. A small internal tool may earn a handful of integration tests over its core paths. A long-lived service with costly failure modes can justify much more. Match the test environment to the property it needs to exercise.

## The Problem

A payment endpoint takes an idempotency key so that a retry cannot charge twice. Its test sends the same request twice, asserts one charge, and passes. In production a client retries while its first request is still running, and the customer is charged twice. The test sent its requests one after the other, so the second always found the first one's stored result: it passed against the broken code too, and nobody had run it there to find out.

Ask what would happen to the test if the named fault were present. In the payment example, the test needs two callers to overlap after the first read. This topic covers how to choose that evidence, how to judge it, and which tests are worth keeping. For the steps to follow while implementing a change, use the [test-first skill](../../superpower-test-driven-development/SKILL.md).

---

## Test Types — What Each One Proves

### Unit Tests — "Does this logic work in isolation?"

A unit test exercises one unit of behaviour — a function, a class, or a deep module through its interface — with controlled inputs, and verifies the output. Default to *sociable* unit tests: let the unit use its real in-process collaborators, and substitute a test double only at a slow or external boundary (the database, the network, the clock). Mocking every collaborator pins the test to today's internal structure, so it breaks on refactors that keep the behaviour; [Module Design](./module-design.md#structuring-around-dependencies) sets which seams get a stand-in. A discount calculator, for example, gets one test per rule and boundary — 20% off 100 returns 80, and a 150% discount throws a validation error — with no database, network or framework involved.

**What unit tests prove:** Your logic is correct when given known inputs.
**What they don't prove:** That the inputs actually look like that in the real system. That the function is wired into the right place. That the database or external service behaves the way your mock said it would.

### Integration Tests — "Do components work together?"

An integration test exercises multiple components working together — your API handler + your database, your service + an external API, your middleware + your routes.

```typescript
// supertest 7
test('POST /api/users creates a user and returns 201', async () => {
  const response = await request(app)
    .post('/api/users')
    .send({ name: 'Kasey', email: 'kasey@example.com' });

  expect(response.status).toBe(201);
  expect(response.body.id).toBeDefined();

  // Verify it's actually in the database
  const user = await db.findUser(response.body.id);
  expect(user.name).toBe('Kasey');
});
```

The Python version has the same shape: drive the endpoint through the app's test client, then read the row back through the repository.

**What this integration test proves:** A valid request returns 201 and the returned ID identifies a stored user with the submitted name. To check validation, send an invalid request and observe the rejection.
**What they don't prove:** That the system handles load, that the UI renders correctly, that the deploy works.

**When the deploy unit isn't a server.** The `request(app)` pattern above assumes a long-running HTTP server. If your deploy unit is a function the platform invokes (a serverless handler), the equivalent integration test invokes the *real exported handler* with a synthetic provider event (e.g. an API-Gateway request object built by a typed factory), running the whole middleware chain — routing, auth, validation, handler — against a real database, substituting only at the composition root. Test the unit you actually deploy: if that's `handler(event)`, drive `handler(event)`, not a server you only construct in tests.

### Schema-Conformance Tests — "Does my code match what external data actually looks like?"

**Does the consumer accept what the producer sends?** Parse independently obtained examples, such as representative stored rows or recorded provider responses, through the consumer's schema. A passing check establishes compatibility with those examples. Refresh samples or check an authorised sandbox when the provider changes. A new status returned by a provider can surprise both your schema and a fake written from that schema. When different teams own the two services, a consumer-driven contract test such as Pact can also check the agreement between them.

**What survives a round trip through storage?** Write a value through the application's own write path, read it back and compare it with what the storage contract promises. A timezone conversion, a composite key or a JSON value can change on the way. Assert equality where the value must be preserved, or the expected normalised value where conversion is intentional. Property-based tools such as fast-check or Hypothesis can exercise many generated inputs. A round trip on a recorded provider sample can check both questions if the test also parses that original sample through the consumer's schema. [API Design](./api-design.md) covers shared contracts.

### End-to-End Tests — "Does the whole system work from the user's perspective?"

An E2E test drives the actual UI (or the API from outside) and verifies the full flow:

```typescript
// Playwright 1.27+ — locate by label, role and accessible name, not CSS selectors
test('user can sign up and see their dashboard', async ({ page }) => {
  await page.goto('/signup');
  await page.getByLabel('Email').fill('test@example.com');
  await page.getByLabel('Password').fill('SecurePass123!');
  await page.getByRole('button', { name: 'Sign up' }).click();

  await expect(page).toHaveURL('/dashboard');
  await expect(page.getByRole('heading', { name: /Welcome/ })).toBeVisible();
});
```

**What E2E tests prove:** The parts in the journey work together under the conditions the harness actually reproduces. If the browser loads a production bundle but talks to a server in test mode, the run establishes only the server behaviour shared by those modes.

**What they cost:** Browser journeys pay for real navigation and setup. Rebuilding the same artifact across several configurations adds to that cost. Wording for eleven licence states can usually be checked in a component. Keep the browser case for a fault it can see, such as keyboard focus moving to the wrong place after navigation. Class membership or static HTML can stay correct while a control is clipped or fails to respond. [Front-end Development](./frontend-development.md#testing-front-end-behaviour) covers component tests, browser journeys and visual evidence.

### Smoke Tests — "Does the deployed system serve real requests?"

A smoke test probes the *live deployed URL* from outside, not an in-process app, right after each deploy. It asserts three things: the health or readiness endpoint is reachable, the primary public entry point serves, and a representative API path returns its expected payload — not merely any 2xx, so a process that accepts connections but cannot serve real responses still fails. It needs no test database. Run it as an automated step that fails the deploy or blocks promotion; [Deployment](./deployment.md#environment-promotion) covers wiring it in as that gate.

### Concurrency and Race-Condition Tests — "Does the guard hold when two callers race?"

Two requests can both read the same value before either writes. A test that records two calls with the right arguments can pass when they run one after the other. Arrange the overlap that causes the fault and check what gets stored.

For example, suppose creating a draft twice under the same key should leave one draft and return a duplicate error to the losing caller. When a unique constraint enforces the rule at the write, both callers can reach the read. A barrier parks each caller there until both have arrived.

```typescript
// Vitest; the test helpers use two real database connections.
// arriveAndWait rejects on timeout if the two reads never overlap.
test('concurrent creates leave one draft under the shared key', async () => {
  const barrier = makeBarrier(2, { failAfterMs: 2_000 });
  onRead(repo, () => barrier.arriveAndWait());

  const results = await Promise.allSettled([createDraft(input), createDraft(input)]);

  expect(results.filter(r => r.status === 'fulfilled')).toHaveLength(1);
  expect(results.filter(r => r.status === 'rejected').map(r => r.reason.code))
    .toEqual(['DUPLICATE_DRAFT']);
  expect(await repo.countByKey(input.key)).toBe(1);
});
```

Put the barrier where the implementation can reach it. If the guard locks before reading, only the first caller can reach that read. Hold the first caller there, observe the second waiting for the same lock, then release the first. A deadline makes a missing signal fail visibly. For a create, an advisory lock on the key or a row lock on an existing parent can serialise callers. A row that does not yet exist offers nothing for `SELECT … FOR UPDATE` to lock. [Data Integrity](./data-integrity.md#enforce-at-both-layers) covers the database constraints.

### Guards — "Does this rule hold for everything, including what is not written yet?"

A guard is one check that a rule holds for every member of a set: every table, every route, every migration, every module's imports. It finds the members itself, from the database's catalogue, the router or the file tree, so a table added next month is covered without anyone writing a test for it. Architecture tests, fitness functions and schema linters are the same idea under other names.

Reach for one when the rule is the same for every member and a member that misses it would be easy to add and hard to notice: every table that holds tenant data has forced row-level security, every route sits behind the authentication check, no module imports across a boundary. A test for each member covers only the members someone remembered.

```typescript
// Vitest 3+, against the real database. The guard asks the catalogue, so a new table is checked with no new test.
const EXEMPT: Record<string, string> = {
  schema_migrations: 'holds only hashes and timestamps, never tenant data',
};

test('every tenant table forces row-level security and has a policy', async () => {
  const { rows: tables } = await owner.query(`
    SELECT c.relname AS name,
           c.relrowsecurity AND c.relforcerowsecurity
             AND EXISTS (SELECT 1 FROM pg_policy p WHERE p.polrelid = c.oid) AS protected
    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE c.relkind IN ('r', 'p') AND n.nspname = 'public'`);

  const tenantTables = tables.filter(t => !Object.hasOwn(EXEMPT, t.name));
  expect(tenantTables.length).toBeGreaterThan(0);
  expect(tenantTables.filter(t => !t.protected).map(t => t.name)).toEqual([]);
  // an exemption for a table that no longer exists is stale, and fails too
  expect(Object.keys(EXEMPT).filter(name => !tables.some(t => t.name === name))).toEqual([]);
});
```

Four things make a guard worth trusting:

- **It selects its subjects independently of the rule.** Select every table and exempt the few that hold no tenant data. Do not select "the tables that have a tenant column": the table that forgot the column is the one you are looking for.
- **It fails when it finds nothing, or far fewer than it should.** Check for an expected subject or a plausible minimum where partial discovery could otherwise go unnoticed. For a rule such as “tests cannot connect to outside hosts”, identify which runners load the guard. A backend setup hook alone leaves browser tests and child processes outside its scope.
- **It has been seen to fail.** Add a broken member on purpose (a table with no policy, inside a transaction you roll back), watch the guard name it, and check that a sound member passes. A guard with real logic of its own earns a few kept tests of that logic; see **Prove the test can fail** below.
- **Its exceptions are named, each with a reason, and cannot go stale.** Use exact names, not patterns. An exemption whose subject has gone fails the guard, and adding one is a reviewed change. An exemption says the rule does not apply here. A known violation waiting for its fix is a different thing: keep those in a separate list that may only shrink, and never let a security gap sit on either list unremarked.

**What a guard proves:** the rule's *structure* is in place for every member — the policy exists, the route is registered behind the check.
**What it doesn't prove:** that the structure does its job. A policy can exist and still let rows through, so keep the behaviour tests that prove the rule on real data; [Multi-Tenant Isolation](./multi-tenant-isolation.md#testing-tenant-isolation) shows the pair for tenant data.

**Guard, static check, or a test for each member?** Where the rule is visible in the source (import boundaries, a migration file's contents), an existing static check such as a linter or dependency-cruiser is the cheapest guard and runs earliest. Where the rule is about what is actually installed (the database's catalogue, the routes the running app registers), only a test against the real system can see it. And a rule over three members that will stay three does not need the machinery: a test for each is fine until the set starts to grow.

### The Testing Pyramid

```
         /  E2E  \          Few — journeys that need the real system
        /----------\
       / Integration \      Moderate — component interactions, API contracts
      /----------------\
     /    Unit Tests     \  Many — fast, cheap, logic and edge cases
    /______________________\
```

The classic default: most tests are **unit tests** (fast, cheap, reliable), some are **integration tests** (verify components work together), few are **E2E tests** (verify critical user journeys). The ratio legitimately shifts with where your risk lives — a database-heavy CRUD app often gets more value weighting integration tests over units (the integration-heavy shape some teams call the *testing trophy*), because its bugs are in queries and wiring, not pure logic.

The pyramid doesn't mean E2E tests are less important — it means they're more expensive per test, so you target them at flows that matter most (signup, checkout, core workflows).

---

## What a Test Costs, and When It Earns Its Place

Tests cost time each time someone runs, investigates or changes them. A test can help drive a design and still add little lasting protection.

- **Run time.** Repeated builds, setup and waits can dominate the time people spend waiting for a pull request.
- **Upkeep.** Someone must read it, understand it and change it each time the code beneath it moves.
- **False alarms.** A test that fails at random, or on a harmless tidy-up, teaches the team to ignore red.
- **Drag on the design.** Code bent out of shape only so that it can be tested, and tests pinned to internals that block the next refactor.

What a kept test buys is a realistic mistake caught before it ships, and the confidence to change the code beneath it. Ask these of a test before you keep it, and of each test a change adds when you review it. They are prompts for judgement, not a scoring sheet:

1. **Who would notice if this broke?** If the failure would be loud, immediate and harmless (a developer's launcher that will not start), the test buys little. If it would be silent or costly (the wrong amount charged, another tenant's rows returned), it buys a great deal.
2. **Could a realistic change break it?** A test that can only fail if the language or a library breaks is testing someone else's code.
3. **Is this the cheapest place that can show the failure?** A decision needs a function call with made-up input, not a whole program. But the place must be able to *show* the failure: a row-level security policy cannot fail in a unit test, and a layout cannot fail without a browser.
4. **Is it already proved?** Two tests that fail for the same reason are one test paid for twice. Merge tests of the same *guarantee*, not of the same line of code: a boundary value and an ordinary value can pass through one line and still be two requirements.
5. **When it fails, will it say what broke?** A failure that points at one cause is worth more than a wide test that goes red for twenty reasons.
6. **Does it fail only when something is wrong?** See the row on flaky tests in **Anti-Patterns** below.
7. **Does it leave the code free to change?** “The cache was invalidated” can pass while the list on screen stays stale. Check the refreshed list if that is the promise. A call *can* be the promise, such as making no external write after refusing a request. Show the refusal and observe the write boundary.

**Where a costly suite usually hides its cost.** These recur in real suites. They are starting points, not a complete list:

- **A plain decision proved by running a whole program,** a server or a browser. Put the deciding where it can be called, and keep a few runs of the real thing for what depends on real tools. [Module Design](./module-design.md#judging-a-proposed-module) sets the limit: extract a piece a reader would recognise as one responsibility, and do not cut one behaviour into fragments to make each one testable.
- **Real waiting.** To show polling stops, observe the first poll, stop it, advance a controlled clock past the next interval and check that the count stays fixed. When actual scheduling matters, wait for its signal with a deadline. Sleeping longer on every green run adds cost while leaving the ordering to chance.
- **Costly set-up repeated** for each test or each file: containers, migrations, servers, production builds, sign-ins. See **Sharing one container, safely** below, and [Deployment](./deployment.md#cicd-pipeline-basics) on building the artifact once.
- **One guarantee proved at several levels,** such as twenty variants of a message driven through a browser when a component test covers the wording and one journey covers the route.
- **Checking spelling for a runtime promise.** A Terraform comment can contain the expected setting while the evaluated configuration omits it. Inspect the evaluated value or exercise its consumer. A source check fits a rule about the source itself, such as a forbidden import.
- **A large harness for a small task.** Scope a cloud emulator to the cases that call it. A test that only parses a stored response can run with that response as input. A whole-process test earns its cost when it checks that the real deployment script leaves the running app alone after a failed migration.
- **Dead tests.** A skip, disabled suite or retired production path can leave a test with no effect.

**Pruning.** Look at the tests of a replaced path, including files outside the patch. Retarget tests of behaviour callers still rely on. Retire a test when its promise has gone or another test demonstrably catches the same fault. A route may skip an authorisation check even when the permission helper works perfectly. A replacement for a required route protection must still catch that bypass. Changing a failing expectation needs a reason from the requirement. A green run alone supplies none.

**Measure the work that matters.** For a slow pipeline, measure its longest chain of jobs and the time spent building, starting services and running cases. For a query-cost promise, exercise representative data as the application role and inspect the work the database does, such as whether its plan uses the index the query relies on. A wall-clock threshold measures a different property. File sizes, test counts, coverage percentages and code ratios can prompt an investigation. They cannot decide which protection to cut.

---

## What to Test for Each Production Concern

Use the rows that apply to the change. The linked topics explain what to assert. Their database examples assume the behaviour depends on stored data or a rule enforced by the engine. A real route can validate input, serialise a supplied result or map an exception in process. When the database enforces the property, exercise the real engine with the application's privileges. A live URL probes the deployed environment from outside.

| Concern | The negative to prove | Harness | What to assert |
|---------|-----------------------|---------|----------------|
| Data validation and transformations | An invalid payload gets a 400 and creates no row | real request validation for the 400, observe the write boundary or read back from the database for the write guarantee | [Testing Data Correctness](./data-integrity.md#testing-data-correctness) |
| Migrations | A new constraint rejects bad rows on INSERT and UPDATE | real DB; replay as owner, assert as runtime role | [Testing Migrations](./schema-evolution.md#testing-migrations) |
| Configuration | A missing variable fails startup by name; `"false"` stays false | pure | [Testing Configuration](./configuration.md#testing-configuration) |
| Error handling | An unexpected error returns a generic 500 that leaks nothing | real error handler with a controlled exception carrying a sensitive marker, then check the public response | [Testing Error Handling](./error-handling.md#testing-error-handling) |
| Health checks | Readiness returns 503 when the database is down; liveness stays 200 | a real DB you can stop | [Testing Resilience](./resilience.md#testing-resilience) |
| Idempotency | Two *concurrent* same-key requests produce one effect | overlapping callers at the real guard, with separate connections when the database enforces it | [Testing Resilience](./resilience.md#testing-resilience) |
| Timeouts, retries and shutdown | A silent stub times out; an unkeyed POST is not retried; SIGTERM lets an in-flight request finish | pure or local stub server; a spawned app process for SIGTERM | [Testing Resilience](./resilience.md#testing-resilience) |
| Authentication and authorization | A request without a session gets 401, and another user's resource is refused server-side | real route and access check, with the database as the application role for database-enforced policy | [Testing Security](./security.md#testing-security) |
| Injection | A hostile payload returns no extra rows and round-trips literally | real DB as runtime role | [Testing Security](./security.md#testing-security) |
| Tenant isolation | Unfiltered or context-less queries and cross-tenant writes reach no other tenant's rows | real DB as runtime role | [Testing Tenant Isolation](./multi-tenant-isolation.md#testing-tenant-isolation) |
| API shape and status | Creates return 201 with the promised resource shape. Empty collections return 200 with the agreed collection shape, such as `{"data":[]}`. | real route and serialisation, with the database when checking persistence | [Testing the API Contract](./api-design.md#testing-the-api-contract) |
| Log scrubbing | A sensitive field never reaches the log output | in-process app, captured log sink | [Scrubbing Sensitive Data](./logging.md#scrubbing-sensitive-data) |
| Deploy smoke | A representative path returns its real payload, not merely any 2xx | live URL | [Smoke Tests](#smoke-tests--does-the-deployed-system-serve-real-requests) above |

---

## Test Infrastructure

### Harness Parity and Proving a Test Can Fail

**Harness parity.** Reproduce the condition the claimed behaviour depends on. Use the production database engine and major version for its policy and locking behaviour. Test row policies through the application’s unprivileged connection, with privileged seeding on a separate connection. PostgreSQL superusers and `BYPASSRLS` roles bypass those policies, as does the table owner unless row-level security is forced. Two overlapping transactions need separate connections. A pool-starvation case may specifically need a pool of one. For a build or startup claim, use the artifact and mode the setting actually affects. [Multi-Tenant Isolation](./multi-tenant-isolation.md#testing-tenant-isolation) gives the read and write cases.

#### Prove the test can fail

Use the observed failure from a test-first change or a reproducer that already exposes the defect. For a refactor with established coverage, run those cases before and after. Use a focused **break-it check** when a new or revised test passes immediately and its ability to catch the fault is unclear, or when a reviewer finds a specific gap in the evidence.

1. Name the test and the fault. Preserve the exact working version, including any uncommitted edits. Use a disposable copy for deliberate faults during review.
2. For a bug fix, run the same test against the actual pre-fix code when practical. Otherwise introduce one plausible fault. For a deadline that includes noon, changing `>=` to `>` exercises the boundary. A stub that always returns false can fail the test even if the fixture only checks 12:01 and misses the reported bug.
3. Run the case and inspect the failure. Did it expose the named fault? A broken import tells you nothing about the deadline. Whatever the result, restore the exact working version, compare it with what you saved and rerun the same test.
4. Record the fault and both outcomes. If both passed, check the fixture, assertion and any other layer that still enforces the rule. If the run used a substitute fault, say whether the reported bug itself was ever observed.

For timing, concurrency or randomness, control the trigger where possible. If it still varies, repeat the test in both the faulty and restored states and record how often each outcome occurred. Overlapping results may leave the check inconclusive. Mutation testing tools can automate deliberate changes across a suite when that broader exercise earns its cost.

#### Check that the test reaches the defect

| How a broken implementation passes | Evidence that distinguishes it |
| --- | --- |
| A top-ten test seeds only two qualifying owners. | Supply eleven qualifying owners and check the expected ten. Removing the cap then changes the result. |
| “Every result is in the UK” holds for an empty list. An error page can also omit the private text a test is looking for. | Seed a qualifying and a disallowed row and check the identities returned. For a page that should serve public content, establish that it served the expected response before checking that private content is absent. |
| A schema test gets the expected rejection from a second missing field. | Start with a known-valid payload, change one field and check its error code or field path. Apply the same principle to a malformed token that also claims to test expiry. |
| A double is set to fail a delete that the application never attempts. | Establish that the real path reached the substitute and that the caller observed the specified failure outcome. |
| A test for parallel work only records calls and arguments. | Arrange the overlap and observe the promised result. If serial execution would satisfy the assertions, the test cannot establish parallel execution. |

**Where the expected value comes from.** Use the requirement, a worked example or a known incident. Generating both the actual and the expected result with the production calculation lets the same mistake appear on both sides. When two independent representations should agree, compare the complete sets or round-trip values through the real write and read paths. A roles table can be compared with the canonical role definitions. If both sides are meant to show the same total, check their agreement and use a known input when the amount itself also matters.

### Test Framework

| Language | Framework | Why |
|----------|-----------|-----|
| TypeScript | **Vitest** | Fast, ESM-native, Jest-compatible API, built-in TypeScript support |
| Python | **pytest** | The standard, excellent fixtures, extensible with plugins |

Alternatives: Jest (TypeScript, older, slower than Vitest), unittest (Python, built-in but verbose).

### Test Environment Setup

Two setup concerns bite early. First, **match the environment to the test**: DOM-dependent tests need a browser-like environment (jsdom/happy-dom) while pure logic tests run faster on a plain node environment — most runners let you select per file, so don't pay the DOM cost for logic tests. Second, **modules that read environment variables at import time crash test *collection***, not just execution, on a clean checkout where those vars are unset — the import runs before any test does. Fix it centrally by injecting inert dummy values in the test config rather than scattering env setup across files.

**Who owns cleanup?** If a fixture creates a temporary workspace, let that fixture remove it. If the application owns a resource and real callers need to release it, exercise its production lifecycle method. A session object that only refers to a workspace has no reason to acquire a public deletion method for an `afterEach` hook.

### Test Database — Use a Real One

**In tests that exercise queries, don't mock the database.** Mocking means you're testing your mocks, not your queries. A query that passes against a mock might fail against a real database (wrong JOIN, missing index, constraint violation). (Pure-logic unit tests don't touch the database at all — this rule is about the tests that do.)

Spin up a real test database:

```typescript
// Vitest 3+ — test/global-setup.ts (config: test.globalSetup, test.fileParallelism: false). Runs once per run, not per file.
import type { TestProject } from 'vitest/node';

let stopDatabase: () => Promise<void>;

export async function setup(project: TestProject) {
  const { url: ownerUrl, stop } = await startTestDatabase();  // e.g. Testcontainers Postgres; its default user is a superuser
  await runMigrations(ownerUrl);                              // schema and seed run as the owner, once for the whole run
  const appUrl = await provisionAppRole(ownerUrl);            // production's grants: LOGIN, NOSUPERUSER, NOBYPASSRLS, owns nothing
  project.provide('ownerUrl', ownerUrl);                      // tests can't see this module's variables, only provided values
  project.provide('appUrl', appUrl);
  stopDatabase = stop;
}

export async function teardown() {
  await stopDatabase();
}

declare module 'vitest' {
  export interface ProvidedContext { ownerUrl: string; appUrl: string }
}
```

```typescript
// Vitest 3+ — test/db-setup.ts (config: test.setupFiles). Runs in every test file.
import { afterAll, beforeAll, beforeEach, inject } from 'vitest';

export let testDb: TestDb;                // the code under test and its tests use this: the runtime role
let ownerDb: TestDb;                      // reset and reseed only

beforeAll(() => {
  testDb = connectTestDatabase(inject('appUrl'));
  ownerDb = connectTestDatabase(inject('ownerUrl'));
});
beforeEach(() => ownerDb.truncateAll());  // clean state per test, as the owner, so the runtime role keeps production's grants
afterAll(async () => {                    // close this file's pools before teardown stops the database
  await testDb.close();
  await ownerDb.close();
});
```

This pair shares one database across all files with a truncate per test, so it sets `fileParallelism: false` to run files one at a time; the per-worker-database alternative is under **Sharing one container, safely** below.

```python
# pytest-asyncio 1.x — migrate once per session as the owner; tests run as the runtime role
@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def owner_db():
    test_db = await create_test_database()   # the container's default user, a superuser
    await run_migrations(test_db)
    await provision_app_role(test_db)        # production's grants: NOSUPERUSER, NOBYPASSRLS, owns nothing
    yield test_db
    await test_db.drop()

@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def db(owner_db):
    app_db = await owner_db.connect_as_app_role()   # what the code under test uses
    yield app_db
    await app_db.close()                            # closes before owner_db drops the database

@pytest_asyncio.fixture(autouse=True, loop_scope="session")
async def clean_db(owner_db):
    yield
    await owner_db.truncate_all()
```

In pytest-asyncio's default strict mode, async fixtures need `@pytest_asyncio.fixture` (as here) and async tests need `@pytest.mark.asyncio`: an unmarked `async def test_…` is not run (and fails outright on pytest 8.4+), and a plain `@pytest.fixture` on an `async def` is never awaited. Setting `asyncio_mode = "auto"` covers both, and the async test examples in this topic assume it. Tests that use a session-loop fixture must run on that loop too, so set `asyncio_default_test_loop_scope = "session"`.

**Options:** Testcontainers is the default: it runs the same Postgres/MySQL version you deploy, in Docker. PGlite (Postgres compiled to WebAssembly, in-process) is fast for single-connection query logic, but it is single-user and single-connection (pglite-socket's multi-connection mode multiplexes that one connection, so it does not change this), so it cannot exercise concurrency, row locks, pool behaviour or the race barrier above. A dedicated test database in your cloud also works. Don't substitute SQLite in-memory for a Postgres stack: it has no row-level security (RLS), no Postgres `jsonb` semantics and no `FOR UPDATE`, so tests pass that production fails.

**Resetting between tests.** Re-running migrations before every test is correct but slow. The fast path is to truncate instead — `TRUNCATE … RESTART IDENTITY CASCADE` across every table, discovered dynamically from the catalog (so new tables are covered automatically), skipping the migration-ledger table. Re-seed any reference data the app treats as a source of truth from the *same* constant the application uses — otherwise truncation silently wipes seeded rows and tests drift from production. Keep the foreign-key-graph invariants in one reset helper rather than scattering them across tests. Three reset strategies, each with the case that breaks it:

| Strategy | Strength | Breaks when |
|----------|----------|-------------|
| Truncate and reseed (the setup above) | Simple; works whatever the code under test does | Parallel files share one database, so their truncates and seeds collide |
| Wrap each test in a transaction and roll it back | Fastest; other connections never see the test's rows | The code commits on a connection the test does not hold (SQLAlchemy 2's `join_transaction_mode="create_savepoint"` turns commits into savepoints, which leads to the last case); a test needs two connections (the race barrier); or the code relies on transaction-scoped settings (`SET LOCAL`, `set_config(…, true)`), which outlive its own transaction once that becomes a savepoint inside the test's |
| Clone a migrated template database per worker (`CREATE DATABASE … TEMPLATE …`) | Parallel-safe, and a clone is faster than re-migrating | Any session is connected to the template while it is cloned; tests within one worker still need one of the resets above |

**Sharing one container, safely.** If many files repeatedly start and migrate a database, share that setup at run or worker scope where the isolation strategy allows it. With one database and a truncate between tests, run the files that use it serially. With parallel workers, give each its own database or equivalent isolated state. Unit tests that never touch it can still run in parallel. Allow for a cold image pull in the setup timeout. The same distinction applies to browsers. Journeys may reuse a server, but each should create or reset the data it relies on. A layout check that skips when an earlier journey leaves extra teams behind has stopped checking layout.

### Choosing a test double

Keep the behaviour named by the test running. Use a stand-in where you need a controlled response, an observable external effect or relief from expensive setup. If the test scripts every internal call, try running those collaborators together. Prefer the application's real value and error types. A lookalike `ApiError` can take a different `instanceof` branch. [Module Design](./module-design.md#structuring-around-dependencies) covers the choice of boundary.

**Preserve the side effect the case depends on.** This registry identifies a server by name. The first call has to record the name and a later request with the same name has to see that record. The real registry uses a fresh in-memory store. The stand-in handles only starting the external process.

```typescript
test('rejects a second registration with the same server name', async () => {
  const registry = createServerRegistry({ store: new Map(), startServer: async () => {} });

  await registry.add({ name: 'reports' });
  await expect(registry.add({ name: 'reports' })).rejects.toMatchObject({ code: 'DUPLICATE_SERVER' });
});
```

If recording the registration is stubbed out, a second successful call fails this test. A different error also fails it. For a guarantee enforced by a database uniqueness constraint, exercise the real database.

**Match the contract at the boundary you chose.** A caller that receives a narrow result from an adapter can use a fake implementing that interface. A fixture representing a successful provider response should satisfy the wire contract, including required fields and any optional values the case depends on. Vary an optional field or send a malformed response deliberately to exercise the corresponding handling. Use independently obtained samples when checking [schema conformance](#schema-conformance-tests--does-my-code-match-what-external-data-actually-looks-like).

**Assert what the caller can observe.** A recording mailer can establish that a request to send one invitation reached it. Delivery needs an observation at the receiving end. A placeholder sidebar appearing in a render establishes little about navigation. Render the component whose behaviour matters and try the action.

### Mocking External HTTP Services

When exercising an external adapter, send its real client requests to a controlled HTTP endpoint. A local stand-in lets the test return a timeout or an error on demand and keeps accidental external effects out of the suite. Keep the production adapter and SDK in the path when request construction, retries or response parsing are what could go wrong.

The two examples use an illustrative billing service at `billing.example.test`. Its charge endpoint returns `id` and `status` on success. A decline returns 402 with an `error.message` string. Each adapter is configured for that host.

**TypeScript — MSW (Mock Service Worker):**

MSW intercepts HTTP requests at the network level. Your application code doesn't know it's being mocked — it makes real `fetch` calls that MSW intercepts.

```typescript
// MSW 3 (ESM-only, Node 22.12+; on MSW 2 the option below is named onUnhandledRequest)
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

const server = setupServer(
  http.post('https://billing.example.test/v1/charges', () => {
    return HttpResponse.json({ id: 'ch_test_123', status: 'succeeded' });
  }),
);

beforeAll(() => server.listen({ onUnhandledFrame: 'error' }));  // default 'warn' lets unmocked calls reach the network; v3 ignores the old name
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

test('returns the charge status from the billing service', async () => {
  const result = await paymentService.charge(1000);
  expect(result.status).toBe('succeeded');
});

test('maps a declined charge to ExternalServiceError', async () => {
  // Override for this specific test
  server.use(
    http.post('https://billing.example.test/v1/charges', () => {
      return HttpResponse.json({ error: { message: 'Card declined' } }, { status: 402 });
    }),
  );

  await expect(paymentService.charge(1000)).rejects.toThrow(ExternalServiceError);
});
```

**Python — respx (for httpx) or responses (for requests):**

```python
# respx 0.23 (httpx 0.28)
import respx
from httpx import Response

@respx.mock
async def test_returns_charge_status():
    respx.post("https://billing.example.test/v1/charges").mock(
        return_value=Response(200, json={"id": "ch_test_123", "status": "succeeded"})
    )

    result = await payment_service.charge(1000)
    assert result.status == "succeeded"

@respx.mock
async def test_maps_declined_charge_to_external_service_error():
    respx.post("https://billing.example.test/v1/charges").mock(
        return_value=Response(402, json={"error": {"message": "Card declined"}})
    )

    with pytest.raises(ExternalServiceError):
        await payment_service.charge(1000)
```

**Testing the adapter’s request path**

```typescript
// BAD: mocking the function — skips serialization, error handling, retry logic
vi.spyOn(billingClient, 'createCharge').mockResolvedValue({ id: 'ch_123' });

// GOOD: mocking the HTTP call — exercises everything except the network
server.use(http.post('https://billing.example.test/v1/charges', () => {
  return HttpResponse.json({ id: 'ch_123', status: 'succeeded' });
}));
```

**A third option for cloud-service SDKs: a local emulator.** For provider SDKs (AWS, GCP) there's an option beyond mocking the HTTP boundary — run a local emulator of the service (e.g. LocalStack) in a container and point the real SDK client at it. This exercises *more* than an HTTP mock: the client's request signing, serialization, pagination, waiters, and error-shape parsing all run. It's viable because an emulator is local, fast and free of side effects. Since March 2026 LocalStack's image needs an auth token, including in CI, and its free plan is aimed at non-commercial use; budget for that, or use a token-free emulator such as moto in server mode or the provider's own local build (DynamoDB Local). Use the SDK's built-in waiters rather than `sleep`s for eventually-consistent operations. Keep HTTP-boundary mocking (above) for arbitrary third-party APIs that have no emulator.

### Test Organization

There are three common layouts; the choice depends on language conventions and team preference.

| Layout | Where tests live | Fits best, and the cost |
|--------|------------------|-------------------------|
| Dedicated folder | A `tests/` tree mirroring the modules it covers, with fixtures and factories beside the tests | Common in Python projects. A rename may touch both trees. |
| Colocated | A file such as `users.repository.test.ts` sits beside `users.repository.ts`, including when the test uses a database | Makes a feature's tests easy to find in TypeScript. Keep test files out of the shipped build. |
| Hybrid | Unit tests colocated; `tests/integration/`, `tests/e2e/` and `tests/fixtures/` for the rest | Suites whose unit tests map 1:1 to source files while integration, E2E and smoke tests don't |

Pytest can discover a file such as `test_pricing.py` alongside the Python module or under `tests/`. Follow the repo's convention and check that its configured test command collects the files in the chosen locations.

**Tests that are about no single file.** Give a guard, migration-replay check or isolation suite a home at the application's level, grouped by what each protects. When one file mixes service rules, HTTP responses and exports because they share a fixture, split along those responsibilities. Repeated error or parsing cases can live with a shared client if the endpoints actually use it. Keep endpoint-specific wiring and response promises covered. Line count alone tells you little about where to split.

**Decide whether your import boundaries cover tests, and say so.** Boundary tools let you treat test code differently from product code, so this is a choice, and an unstated one gets made by accident. If shared or platform code may not depend on a feature, then a test of that code which borrows a feature's table depends on the feature too, and it breaks when the feature changes. A string of raw SQL hides that dependency from an import check. Such a test is better served by a small table it creates and drops itself. Tests at the application's level are the usual exception: they exist to exercise features together, so let them import features through their public entry points.

### Test Data Factories

Keep the decisive inputs visible. Two explicit values can be clearer than a factory. When many cases need the same valid object, a factory with narrow overrides keeps each case readable. An empty-tenant test is easiest to understand when it creates that tenant and no records of its own. Test data shared with a populated tenant should be there because the case needs to distinguish the two. Avoid calculating expectations as offsets from unrelated fixture data.

**TypeScript:**
```typescript
function buildTestUser(overrides: Partial<User> = {}): User {
  return {
    id: crypto.randomUUID(),
    name: 'Test User',
    email: `test-${crypto.randomUUID().slice(0, 8)}@example.com`,
    role: 'member',
    createdAt: new Date().toISOString(),
    ...overrides,
  };
}

// In tests — readable, only specifies what matters
test('the permission rule allows an admin to delete a member', () => {
  const admin = buildTestUser({ role: 'admin' });
  const target = buildTestUser({ role: 'member' });
  expect(canDeleteUser(admin, target)).toBe(true);
});
```

**Python:**
```python
def build_test_user(**overrides) -> User:
    defaults = {
        "id": str(uuid4()),
        "name": "Test User",
        "email": f"test-{uuid4().hex[:8]}@example.com",
        "role": "member",
    }
    return User(**{**defaults, **overrides})
```

**Libraries do this for you:** fishery (TypeScript), factory_boy, or polyfactory, which builds Pydantic models from their type hints (Python). Use Faker for realistic values, seeded with a fixed value so a failing run reproduces.

**Build versus persist.** Where both are useful, distinguish a factory that builds an in-memory object from one that persists a row through the application and returns its generated values. A small case that only reads the object can use the builder.

**A helper that creates nothing must fail.** A `create` helper returns the row it stored, or throws. An insert that touched no rows (a conflict clause, a row-level security policy, a missing parent) must not hand back nothing for the test to carry on with. The same goes for what a test depends on: a helper that "uses the first company it finds" passes on a developer's seeded database and tests nothing on an empty one. And a set-up step that fails must fail the test, not skip it, because a skipped test shows green in the report. Now and then, run a file alone and the suite in shuffled order: a test that passes only after its neighbours is leaning on what they left behind.

**Schemas validate; they don't generate.** Passing an object through your Zod/Pydantic schema proves it is valid. It fills in only the defaults the schema declares; it doesn't generate anything else, and a missing required field still throws:

```typescript
// Zod 4
const testUser = UserSchema.parse({
  name: 'Test User',
  email: 'test@example.com',
  // fills only fields declared with .default(); a missing required field throws
});
```

---

## Anti-Patterns

| Don't | Do Instead | Why |
|-------|-----------|-----|
| Test only the happy path | Test error cases, edge cases, boundary conditions | Happy path tests miss the bugs that break production |
| Mock the database in integration tests | Use a real test database | Mock tests pass even when real queries fail (wrong JOINs, constraint violations) |
| Treat a green run as proof of a particular regression | Check the case reaches the failure condition. Use the [break-it check](#prove-the-test-can-fail) if the evidence is unclear. | An unrelated failure or an undemanding fixture can conceal a gap. |
| Write tests that test the framework/library | Test YOUR code — your logic, your transformations, your wiring | Testing that `z.string().parse("hello")` works is testing Zod, not your app |
| Bury the decisive input in shared setup | Show it in the case. Use factories for repeated, incidental detail. | An oversized fixture can hide the one value that should distinguish good behaviour from broken behaviour. |
| Put every case at the same level | Pick the least costly test that can expose the fault. Keep a real integration or browser case when wiring, layout or interaction matters. | A pure test misses a broken connection. Repeating all rule variants in a browser pays repeatedly for that connection. |
| Test implementation details (private methods, internal state) | Test behaviour (inputs → outputs, side effects) | Implementation changes break detail-tests even when behaviour is correct |
| Skip testing error responses | Test that errors return the right status code, format, and don't leak internals | Untested error paths are the ones that expose stack traces in production |
| Retry until green or raise a timeout to clear a failure | Look for shared state, a missing prerequisite, timing in the test or a real race. Wait for an observable condition with a deadline. If quarantine is necessary, give it an owner and a route back into the normal run. [Condition-based waiting](../../dev-condition-based-waiting/SKILL.md) | A later pass leaves the original failure unexplained. |
| Test in production by accident | Use test databases, test API keys, test email addresses | Production side effects from tests (real emails, real charges) are incidents |

**When a change turns a failing run green, check what changed.**

- **Assertion or snapshot.** Replacing `toBe(80)` with `toBeDefined()` accepts a wrong total. Read a snapshot diff against the requirement before accepting it.
- **Expected answer or double.** Deriving the expectation from the calculation being tested, or stubbing that calculation itself, allows the wrong implementation to pass.
- **Fixture or type.** Changing shared data or silencing a type error with a cast can remove the case real callers hit. Rerun the cases that rely on that fixture.
- **Control flow.** A swallowed assertion, early return, conditional skip or leftover `.only` can leave a successful command with no result for the affected case. Check what the runner actually executed, including teardown.
- **Production path or test selection.** A branch that recognises a fixture ID or test mode can bypass the faulty production path. A changed include pattern can remove the file altogether. Confirm that the real path and the intended tests still run.

---

## Deciding for Your Project

1. **Test framework?** Vitest for TypeScript, pytest for Python — recommended defaults.
2. **Test database strategy?** The same engine, major version and harness locally and in CI (Testcontainers by default), with the code under test connected as the runtime role. Choose the reset strategy together with parallelism (see **Resetting between tests**).
3. **What needs lasting protection?** For a production service, start with the contracts callers depend on, including validation, error responses, access control and tenant isolation wherever they apply. For a throwaway prototype, follow the human’s decision about whether its question needs any tests.
4. **Which journeys need a browser?** Choose the journeys whose important failure modes need real interaction, rendering or wiring. Exercise wording and rule variants at component or function level when those tests can catch the fault. The number follows from those decisions.
5. **Which tests actually run?** Trace the workflow command through its script, config, include patterns and skips. Check the run shows each required kind of test was collected and executed on the intended revision. A healthy total from the default command can hide an entire database or browser suite. Give each suite an explicit place to run. Put checks for risks that must block a merge in the required gate. For a broader scheduled check, make sure its entry point still works and someone sees failures. See [Deployment](./deployment.md#cicd-pipeline-basics) for pipeline stages, required gates and building the artifact once.
6. **How do you stand in for each external service?** Decide per service: an HTTP-level mock (MSW, respx) by default, a local emulator where the provider's SDK has one, and a periodic conformance run against the provider's sandbox to catch drift in your mocks.

---

## Related Topics

Each production concern's owning topic is linked from the table in **What to Test for Each Production Concern**; the entries here are for the craft.

- **Seams and test doubles** — [Module Design](./module-design.md#structuring-around-dependencies) decides which dependencies get a real stand-in, an in-memory port fake or an HTTP mock, and why tests are replaced rather than layered when modules merge.
- **The incidents behind these rules** — [Pitfalls](./pitfalls.md#when-writing-tests) covers the test pool that hid a deadlock, the teardown that failed a green run, the tamper test that flipped a dead bit, and high-value tests gated out of CI.
- **What the race tests guard** — [Resilience](./resilience.md#the-idempotency-key-pattern) for the check-then-act race behind idempotency keys, and [Data Integrity](./data-integrity.md#database-transactions) for the transactions and locks that close it.
