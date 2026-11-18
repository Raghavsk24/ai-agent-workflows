This is a 2022 Cloudflare engineering blog post by Yuchen Wu and Andrew Hauck. It explains why Cloudflare replaced NGINX, its main proxy service, with Pingora, a new HTTP proxy built in-house in Rust. It covers the NGINX limits behind the rewrite, Pingora's design, and its results. Pingora now serves over 1 trillion requests a day while using about a third of the CPU and memory of the old infrastructure.

**Key takeaways**

1. **Better connection reuse**: NGINX keeps a separate connection pool per worker, so adding workers scattered connections. For one major customer, connection reuse rose from 87.1% to 99.92%, cutting new connections to its origins by 160x.
2. **Lower resource use**: In production, Pingora consumes about 70% less CPU and 67% less memory than the old service under the same traffic load.
3. **Faster responses**: Traffic shows a 5 ms reduction in median time-to-first-byte and an 80 ms reduction at the 95th percentile.
4. **Safer code**: NGINX is written in C, which is not memory safe by design. Pingora has served a few hundred trillion requests without a crash from its service code.
5. **Faster feature delivery**: HTTP/2 upstream support was added to Pingora without major hurdles, which let Cloudflare offer gRPC to customers shortly afterward.
