# WebSocket Contract: Authentication Flow (003-search-tools)

**Date**: 2026-04-11  
**Purpose**: Define the WebSocket communication contract for Bilibili QR code authentication

---

## Overview

This document defines the WebSocket message types and payloads for handling Bilibili authentication via QR code. The authentication flow is triggered when the backend attempts to search Bilibili but lacks valid credentials.

---

## Authentication Flow

```
User searches → Backend needs auth → Frontend displays QR → User scans → Auth complete → Auto-retry search
```

### Sequence Diagram

```
Frontend                                    Backend
   |                                            |
   |------- 1. GUIDE_SEARCH (query) ----------> |
   |                                            |
   |<-- 2. AUTH_REQUIRED (qrcode_data) --------|
   |          [need Bilibili auth]              |
   |                                            |
   | 3. Display QR code in modal               |
   |                                            |
   |------- 4. AUTH_STATUS (check) ----------> |
   |                                            |
   |<-- 5. AUTH_STATUS (status: scanning) ----|
   |                                            |
   | 6. User scans QR code with Bilibili App   |
   |                                            |
   |------- 7. AUTH_STATUS (check) ----------> |
   |                                            |
   |<-- 8. AUTH_STATUS (status: confirming) --|
   |                                            |
   |------- 9. AUTH_STATUS (check) ----------> |
   |                                            |
   |<-- 10. AUTH_SUCCESS (credential saved) --|
   |                                            |
   |<-- 11. GUIDE_SEARCH_RESULTS (results) ----|
   |          [Auto-retry original search]      |
```

---

## Message Types

### Client → Server

| Message Type | Purpose | Payload |
|-------------|---------|---------|
| `GUIDE_SEARCH` | Initiate a guide search | `{ query: string, sources?: string[] }` |
| `AUTH_STATUS` | Check authentication status | `{ action: "check", provider: "bilibili" }` |

### Server → Client

| Message Type | Purpose | When Sent |
|-------------|---------|-----------|
| `AUTH_REQUIRED` | Request user to authenticate | When Bilibili search needs login |
| `AUTH_STATUS` | Update on authentication progress | During QR code scanning/confirmation |
| `AUTH_SUCCESS` | Authentication completed | When login succeeds |
| `AUTH_ERROR` | Authentication failed | When timeout or error occurs |
| `GUIDE_SEARCH_RESULTS` | Return search results | After successful auth + search |

---

## Message Schemas

### AUTH_REQUIRED (Server → Client)

**Purpose**: Notify frontend that Bilibili authentication is required

```json
{
  "type": "AUTH_REQUIRED",
  "payload": {
    "provider": "bilibili",
    "qrcode_data": "base64_encoded_qr_image",
    "qrcode_terminal": "ascii_art_for_terminal",
    "expires_at": "2026-04-11T10:35:00Z",
    "message": "Please scan the QR code with Bilibili App (valid for 180 seconds)"
  },
  "timestamp": 1712826900
}
```

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `provider` | `string` | ✅ | Always "bilibili" |
| `qrcode_data` | `string` | ✅ | Base64 encoded PNG image data |
| `qrcode_terminal` | `string` | ✅ | ASCII art representation for fallback |
| `expires_at` | `string` | ✅ | ISO 8601 timestamp when QR expires |
| `message` | `string` | ✅ | Human-readable instruction |

### AUTH_STATUS (Bidirectional)

#### Client Request

```json
{
  "type": "AUTH_STATUS",
  "payload": {
    "action": "check",
    "provider": "bilibili"
  }
}
```

#### Server Response

```json
{
  "type": "AUTH_STATUS",
  "payload": {
    "provider": "bilibili",
    "status": "scanning",
    "message": "QR code scanned, waiting for confirmation...",
    "next_step": "Please confirm login in the Bilibili App"
  }
}
```

**Status Values**:

| Status | Description | User Action |
|--------|-------------|-------------|
| `pending` | QR code generated, waiting for scan | User should scan QR code |
| `scanning` | QR scanned, waiting for confirmation | User should confirm in App |
| `confirming` | User confirmed, processing | Wait for completion |
| `timeout` | QR code expired | Generate new QR code |
| `done` | Authentication successful | Auto-continue to search |
| `error` | Authentication failed | Show error message |

### AUTH_SUCCESS (Server → Client)

```json
{
  "type": "AUTH_SUCCESS",
  "payload": {
    "provider": "bilibili",
    "message": "Login successful! Credentials saved.",
    "auto_retry": true,
    "original_query": "原神攻略"
  }
}
```

### AUTH_ERROR (Server → Client)

```json
{
  "type": "AUTH_ERROR",
  "payload": {
    "provider": "bilibili",
    "error": "timeout",
    "message": "QR code expired. Please try again.",
    "retryable": true
  }
}
```

**Error Types**:

| Error | Description | Retryable |
|-------|-------------|-----------|
| `timeout` | QR code expired | ✅ Yes |
| `cancelled` | User cancelled login | ✅ Yes |
| `network` | Network error during login | ✅ Yes |
| `unknown` | Unexpected error | ⚠️ Maybe |

---

## State Machine

```
                        ┌─────────────────┐
                        │    IDLE         │
                        └────────┬────────┘
                                 │ GUIDE_SEARCH
                                 ▼
                        ┌─────────────────┐
                        │  CHECKING_AUTH  │
                        └────────┬────────┘
                                 │ auth_required?
                    ┌────────────┴────────────┐
                    │ Yes                     │ No
                    ▼                         ▼
            ┌──────────────┐        ┌──────────────────┐
            │  SHOW_QR     │        │  SEARCHING       │
            └──────┬───────┘        └──────────────────┘
                   │                                    │
       ┌───────────┴───────────┐                       │
       │                       │                       │
       ▼                       ▼                       ▼
┌─────────────┐      ┌──────────────────┐    ┌──────────────────┐
│  SCANNING   │      │  TIMEOUT         │    │  RESULTS_READY   │
└──────┬──────┘      └──────────────────┘    └──────────────────┘
       │
       ▼
┌─────────────────┐
│  CONFIRMING     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  AUTH_SUCCESS   │
└────────┬────────┘
         │
         └───────→ SEARCHING (auto-retry)
```

---

## UI Components

### Required Frontend Components

| Component | Purpose | Props |
|-----------|---------|-------|
| `AuthModal` | Display QR code and status | `isOpen`, `provider`, `qrcodeData`, `status`, `onClose`, `onRetry` |
| `QRCodeDisplay` | Show QR code image | `data`, `size`, `expiresAt` |
| `AuthStatusIndicator` | Show scanning progress | `status`, `message` |

### Component States

| State | UI Display | User Action |
|-------|-----------|-------------|
| `pending` | Show QR code with timer | Scan with Bilibili App |
| `scanning` | Show "Scanned!" + spinner | Confirm in App |
| `confirming` | Show "Confirming..." | Wait |
| `timeout` | Show timeout message + retry button | Click retry |
| `error` | Show error message + retry button | Click retry |

---

## Error Handling

### Client-Side

1. **QR Code Expiration**: Client should display countdown timer
2. **Connection Loss**: Reconnect and re-check auth status
3. **Invalid Response**: Show error, offer manual retry

### Server-Side

1. **QR Generation Failure**: Return AUTH_ERROR with retryable=true
2. **Session Timeout**: Return AUTH_ERROR with timeout code
3. **Credential Save Failure**: Log error, allow retry

---

## Security Considerations

1. **QR Code Data**: Only share QR code image data, never credentials
2. **Session ID**: Use temporary session tokens for auth flow
3. **Timeout**: QR codes expire after 180 seconds (Bilibili default)
4. **Retry Limit**: Max 3 retries per session to prevent abuse

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-04-11 | Initial authentication flow contract |
