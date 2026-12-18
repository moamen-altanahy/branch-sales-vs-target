- URL: pending the first deploy
- Vercel project id: `prj_EczxGR1Qy3C98dUUAq2yOcABqnSd`
- Production branch: `staging`
- Database: its own Neon project, `branch-sales-vs-target-staging`

A push to `staging` deploys it. The deployment protection is cleared on this project on
purpose: a staging environment that answers 302 to Vercel Authentication is not something a
stranger can try, which is the point of having one.
