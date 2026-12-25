# Platform integration status

## YouTube
The adapter is a safe placeholder. To enable metadata, configure YouTube Data API credentials and implement only endpoints and fields allowed by current Google/YouTube terms. The Data API does not grant general rights to download video streams. Direct media acquisition remains disabled unless an officially approved mechanism is available for the specific content and operation.

## Facebook / Meta
The adapter is a safe placeholder. Register a Meta app, request the relevant review/permissions, and implement only authorized API operations for eligible content. Private content and login restrictions must not be bypassed.

## User-uploaded files
This is the currently implemented processing path. Users must upload media they own or are authorized to process. FFmpeg converts the uploaded source or extracts audio.
