# KV Workspace, the native iOS app

The real app: a native SwiftUI client for the KV Workspace service,
built and signed on a GitHub macOS runner against the principal's own
Apple Developer account, and uploaded to TestFlight by CI. The app is
a thin client over the same live API the web app uses
(https://mykv.stegverse.org/api): one-card entry, standing read from
the chain, acts receipted in the member KV, EOS over the member record
only, projections verified on read, and cross-KV workspace
coordination. The app caches nothing; the record is the state.

Contents:
- App/ — the SwiftUI sources (app entry, models, API client, views)
  and Info.plist.
- project.yml — the XcodeGen project spec. No hand-kept pbxproj: CI
  generates the project on the runner (xcodegen generate).
- .github/workflows/testflight.yml — archive with automatic signing
  via an App Store Connect API key, export the IPA, upload to
  TestFlight.

Parameters (the principal's, set once):
- Bundle ID: org.stegverse.kvworkspace (project.yml; must match the
  App Store Connect app record).
- Team ID: supplied to CI as the TEAM_ID secret.

## The principal's three acts (App Store Connect, once)

1. Create the app record. App Store Connect, My Apps, +: platform
   iOS, name "KV Workspace", bundle ID org.stegverse.kvworkspace
   (register the ID under Certificates, Identifiers & Profiles,
   Identifiers, if it does not exist yet), SKU kv-workspace.
2. Create an API key. App Store Connect, Users and Access,
   Integrations, App Store Connect API: generate a key with Admin
   access (so CI can manage signing), download the .p8 (it downloads
   exactly once), and note the Key ID and the Issuer ID.
3. Set the repo secrets. In this repo's GitHub Settings, Secrets and
   variables, Actions: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8 (the
   .p8 file's contents pasted as-is; a base64 form, ASC_KEY_P8_B64,
   is also accepted), TEAM_ID (the team id from the account's
   Membership details page).

Then run the workflow (Actions, TestFlight, Run workflow). The build
appears in TestFlight after Apple's processing; add yourself as an
internal tester and install it from the TestFlight app.

## Stated bounds

- First compile happens in CI: this package is written and reviewed
  but has not been compiled on this node (iOS builds require macOS;
  this node is Linux). Any first-run fixes land as ordinary commits.
- Placement: this tree is staged in the coordinator workspace at
  ~/workspace/kv-workspace-app/native/. Its repo home (proposed:
  StegVerse-Labs/kv-workspace-app) is a carriage act that follows the
  principal's word.
- Android: the same client shape ports to Kotlin/Compose against the
  same API. Android builds and signs on Linux with the principal's
  keystore, sequenced whenever he directs it.
