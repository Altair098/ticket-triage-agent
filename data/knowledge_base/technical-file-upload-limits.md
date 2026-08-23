# File Upload Limits and Failures

The standard upload size limit is 25MB per file; the bulk import tool has a lower practical limit
of roughly 5MB before timeout risk increases on standard connections due to synchronous
processing. Uploads failing silently (no error shown) are typically a client-side network
interruption rather than a server-side rejection, and are best diagnosed with a browser console
log. Timeouts on the bulk import tool for files near or above 5MB are a known constraint, not a
bug, and should be routed to use the standard upload path or split into smaller batches.
