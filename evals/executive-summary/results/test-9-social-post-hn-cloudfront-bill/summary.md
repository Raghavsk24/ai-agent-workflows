This is a "Tell HN" post by a developer whose side project runs Next.js on AWS CloudFront and Lambda@Edge. A serverless function accidentally called itself in a loop, and the bill grew before the author noticed. The post explains why AWS billing alerts came too late. It asks whether serverless is safe for a small startup.

**Key takeaways**

1. **Runaway bill**: The loop ran for 24 hours, using over 70 million Gb-Second, and the bill settled at $4600.
2. **Alert came too late**: The $300 budget alert fired only after the author already owed $1,484, because CloudFront charges are reported with a delay.
3. **Alarms are per region**: CloudWatch alarms must be set up region by region, but the charges came from all points of presence.
4. **Shield did not help**: AWS Shield Standard, included with CloudFront, was not activated for this loop.
5. **Serverless tradeoff**: Serverless offers free PR preview branches and easy scaling, but such surprise charges can ruin a startup.
