A Hacker News post by a developer whose self-calling serverless app racked up a $4,600 AWS bill. He asks whether serverless suits small startups.

**Key takeaways**

1. **Runaway loop**: A function called itself with a 30-second timeout, running 24 hours before he could stop it.
2. **Late alerts**: His $300 budget alert showed $1,484 the next morning; CloudFront charges arrive late. The final bill was $4,600.
3. **Regional alarms**: CloudWatch alarms are set per region, but charges came from every point of presence.
4. **Shield gap**: Shield Standard, included with CloudFront, did not activate for this loop.
5. **Tradeoff**: He still likes serverless for easy scaling, but says such charges can ruin a startup.
