# Deployment guide | Bay Shift

**State on December 26, 2026.** The Windows release passed local checks. No public deployment, provider account change, billing activation or push occurred. The [source repository](https://github.com/ebonniol/bayarea_bikestation) is public. It does not contain the ignored release. A GitHub link is not a running demo.

## Hosting decision

| Candidate | Documented free resources | Implication |
|---|---|---|
| [Render Free web service](https://render.com/docs/free) and [static site](https://render.com/docs/static-sites) | $0 web instance, [0.1 CPU, 512 MB](https://render.com/docs/blueprint-spec), ephemeral filesystem, 750 instance hours per workspace per month. Sleeps after 15 minutes idle. [Wake-up can take about a minute](https://render.com/articles/from-side-project-to-production-scaling-your-first-app). | Preferred trial. Static files can load independently from the sleeping API. Anonymous HTTPS access and configurable response headers. No durable disk required. |
| [Koyeb Free](https://www.koyeb.com/docs/reference/instances) | $0, 0.1 vCPU, 512 MB, 2 GB SSD, no persistent volume on Free. [Account verification may require a card](https://www.koyeb.com/docs/faqs/pricing). | Similar compute pressure. Do not add payment details. Separate static hosting still needed for outage resilience. |
| [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview) | CPU Basic has 2 cores, 16 GB RAM and 50 GB ephemeral disk. Creating a compute Space requires a paid plan despite zero hourly CPU Basic pricing. Static Spaces are free. | Exclude new Docker Spaces under the no-payment constraint. |

The local peak of about 239 MiB is encouraging. A 0.1 CPU instance may exceed the 90-second job deadline for larger MILPs. A free service has no uptime guarantee. Verify cold and warm runs on the actual instance. If full live use proves impractical, seek owner approval before reducing the allowed searches or switching to a static-only deployment. The example is still available during a failed call.

## Account and release steps

1. Connect Render to a **free Hobby workspace** with no payment method, paid add-ons, database, persistent disk or automatic billing. Review [current pricing](https://render.com/pricing) and monthly limits. If the account requires payment, identity confirmation by card or a paid upgrade, stop. Do not paste tokens into chat. Authorize GitHub access only to the release repository.
2. Use the local `dist/bay-shift` or extract `dist/bay-shift.zip` into a clean directory **outside** the research repository. Verify that Dockerfile, render.yaml and manifest.json are at the root. Never use the entire research repository as the Docker context. Create an empty private GitHub repository named `bay-shift-release` in the owner account. Once authorized, run from the extracted root.

~~~powershell
git init -b main
git add -- Dockerfile render.yaml manifest.json requirements.txt app config src outputs
git diff --cached --stat
git commit -m "Package Bay Shift frozen runtime"
git remote add origin https://github.com/ebonniol/bay-shift-release.git
git push -u origin main
~~~

3. In Render choose **New → Blueprint** and that release repository. Review [the blueprint](../deploy/render.yaml) before applying. Confirm exactly one Free Docker web service and one static site. No paid resource is permitted. Leave WEB_ORIGINS empty initially or provide the assigned static HTTPS origin if known. If the wizard requires a nonempty value before assigning URLs, use `https://invalid.example` temporarily. The same-origin Docker UI can work at this stage. Automatic deploys are off.
4. Copy the assigned API and static origins, without paths or trailing slashes. Set WEB_ORIGINS on the API to the static origin. Redeploy the API. Check `/healthz` for status ok and 610 scenarios. In the **research** root rebuild the split-host package, substituting the real origin. The original bundle uses same-origin API requests, so an unchanged static site will only provide the example.

~~~powershell
.venv-deploy/Scripts/python.exe src/build_release.py split --api-origin https://YOUR-API-HOST
~~~

5. In the private release checkout, replace only app/frontend/demo.json and manifest.json with the corresponding files from dist/split. The two builds must use identical source and products. Review the diff, commit and push that change on approval. Manually deploy the new commit to **both** Render services. Confirm requests from the static page reach the correct backend. The public link to share is the assigned static origin. Retain the previous working commit for rollback.
6. From an external connection in a signed-out browser test the static URL, map tiles, attribution, station selection, default result, different objective, cache hit, invalid setting, busy response and recovery. Check both mobile and desktop. Block API access locally in developer tools and reload the static site. Verify Precomputed remains visible and no changed plan is claimed. Repeat following idle sleep, inspect memory and service logs, and only then publish the verified link in the README and portfolio materials.

The Docker entry point runs Python 3.12 and one Uvicorn worker on the provider PORT. To test locally with Docker from the extracted directory, run `docker build -t bay-shift .` then `docker run --rm -p 127.0.0.1:8791:8000 bay-shift`. Docker was unavailable on the build workstation. Linux dependency resolution was checked separately.

## Security and operations

Only app/frontend is served as static files. The catalog and demo are public by design. Never put credentials or private inputs there. The container runs as an unprivileged numeric user. It needs no application secrets. Public docs and debug mode are disabled. Run one worker and one instance so the in-memory controls are global. The server limits concurrency to 32, accepts JSON bodies up to 4 KiB within five seconds and validates strict bounds and eligible combinations. It allows 90 plan requests and six new solver launches per rolling minute, with one child at a time and a 32-entry result cache. A 90-second deadline kills the job. Browser cancellation need not stop already running jobs. The client times out at 100 seconds.

Admission controls are process-local. They cannot prevent a determined visitor from occupying shared capacity. Monitor 429, 503 and 504 responses, RSS and cold starts. Configure additional provider controls only within free limits. Ignore untrusted forwarded headers. Allow only explicit HTTPS origins in WEB_ORIGINS. CSP denies framing by default. See [embedding instructions](../portfolio/README.md) for both hosts. No live commercial solver is involved.

## Data, mapping and publication

The owner confirms permission for personal project use and redistribution of the local data products. The [historical challenge announcement](https://www.baaqmd.gov/~/media/files/communications-and-outreach/publications/news-releases/2014/2014-017-bikesharecontest-032414.pdf) and [dataset listing](https://www.kaggle.com/datasets/benhamner/sf-bay-area-bike-share) do not establish the exact license for the local four-file snapshot. This release relies on the owner's assurance. Archive the original terms before wider reuse. The public example contains station names and positions, observed hourly counts and derived results. No trip-level or raw status data is in the release.

- [OpenStreetMap attribution and ODbL](https://www.openstreetmap.org/copyright) apply to the underlying map data. Retain attribution on screen and in exported screenshots. For distribution of a derived database, review attribution, access and share-alike obligations separately from code licensing.
- [OSM tile policy](https://operations.osmfoundation.org/policies/tiles/) requires visible attribution, valid web referrers and normal HTTP caching. Use direct browser requests, no prefetch, bulk downloads or offline tile archives. The community service has limited capacity. Change provider before scaling.
- Directed car matrices are frozen [FOSSGIS OSRM](https://routing.openstreetmap.de/about.html) results. The app credits OSM, links OSRM and offers Fix the map. It makes no routing calls while serving visitors. Refresh only within permitted usage, with attribution, a valid identifier and at most one request per second.
- Satellite is fixed NASA EOSDIS GIBS Terra MODIS imagery for August 25, 2015. Credit NASA and follow [media guidance](https://www.nasa.gov/nasa-brand-center/images-and-media/), including third-party exceptions. No endorsement is implied. Both online layers send ordinary tile requests to third parties. Plain stops further basemap requests. Keep the bundled Leaflet license.

## Finalize the research repository

After reviewing the source and screenshots, run the following **in the original repository**. The deletion staged for the accidental pager-help file removes only its Git entry. Its local copy is preserved. These commands are for the owner and have not been run automatically.

~~~powershell
git status --short
git add -- .gitignore README.md AGENTS.md PROJECT_SPEC.md app deploy docs portfolio src/build_release.py src/check_file_accessibility.py tests/check_application.py tests/check_guards.py tests/check_public_files.py tests/check_release.py outputs/reports/final_validation_report.md
git diff --cached --check
git diff --cached --stat
git commit -m "Finalize Bay Shift documentation, portfolio assets and isolated deployment"
git push origin main
~~~
