# Webhook Troubleshooting

Webhooks retry up to 5 times over 24 hours on failure, then are marked as failed and require
manual replay. Common causes of webhooks not firing: the endpoint returning a non-2xx response,
the endpoint being unreachable at delivery time, or the webhook subscription being paused after
repeated failures. Endpoint reachability should be re-verified independently of the account's
webhook logs, since a webhook subscription can auto-pause after consecutive failures without
an obvious error surfaced to the user.
