# Bruno API collection

Open this folder as a Bruno collection and select the `local` environment.

1. Start the application using the root README.
2. Set `baseUrl` to the running server URL.
3. Run Health, Register player, Login, Categories, Questions, Current user and Leaderboard in order.
4. Registration uses a fixed example identity. Before repeating the registration request, either use a new test email/username or reset the local test database. Do not use a real person's password or email.
5. To run the admin requests, create an administrator with `flask --app app create-admin`, then set `adminEmail` and `adminPassword` as local environment variables in Bruno. Do not commit real credentials.
6. Run Admin login first, then Admin question bank and Admin users. Bruno's cookie jar should retain the login session for subsequent requests.

The requests assert expected HTTP status codes. Capture actual response evidence after running them. A collection file is a test aid; it is not proof that manual API tests have passed.
