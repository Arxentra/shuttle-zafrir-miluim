Current State
Logging Approach: Scattered console.log/error/warn with no centralized logger (~10% file coverage) Major Issues:
API layer has almost no error logging (auth, leads, recordings)
Empty catch blocks silently swallow errors
No request/response interceptors
Emojis in logs (violates your instructions)
Critical Missing Logging
🔴 Priority 1: API Layer
src/store/features/auth/auth.api.ts - All 6 catch blocks missing logs
src/store/features/lead/lead.api.ts - No error logging
src/store/features/record/record.api.ts - No error logging
src/store/base-api.ts - No interceptors for requests/responses
🔴 Priority 2: Silent Failures
src/utils/files/index.ts:31 - Empty catch
src/utils/notification-service.ts:73-87 - 3 empty catches
src/utils/local-storage/index.ts - Missing logs in setItem/getItem
🟡 Priority 3: Lifecycle Events
Recording start/stop/pause/resume
File operations (save/delete/upload)
Background task registration
Well-Logged Areas ✅
src/utils/android-recording-manager.ts
src/components/recorder/hooks/use-android-recorder.ts
src/utils/background-recording-service.ts
Implementation Plan
Create centralized logger (src/utils/logger.ts)
Add API error logging (7 API files)
Fix empty catch blocks (3 utility files)
Add request/response interceptors (base-api)
Remove emojis (src/utils/audio-combiner.ts)
Add lifecycle logging (recording/cache operations)
