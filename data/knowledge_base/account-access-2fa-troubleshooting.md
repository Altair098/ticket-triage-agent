# Two-Factor Authentication Troubleshooting

2FA codes are sent via SMS or an authenticator app depending on account settings. SMS delays are
usually carrier-side and resolve within a few minutes. If codes never arrive, confirm the phone
number on file is correct under Account Settings > Security. Authenticator app codes rely on
device clock sync; a code that is consistently rejected usually means the device clock has
drifted. 2FA cannot be disabled by the user directly for security reasons and requires identity
verification by an agent if the user has lost access to both the phone and backup codes.
