Cloudflare explains why it replaced NGINX with Pingora, a new Rust-based HTTP proxy it built in-house, and how the switch paid off in production.

**Key takeaways**

1. **Connection reuse**: NGINX pools connections per worker, so adding workers means fewer reused connections. Pingora shares them across all threads, lifting one major customer's reuse ratio from 87.1% to 99.92%.
2. **Speed**: Median time to first byte drops 5 ms, and the 95th percentile drops 80 ms.
3. **Efficiency**: Pingora uses about 70% less CPU and 67% less memory than the old service under the same traffic.
4. **Safety**: Rust prevents memory-safety bugs, and Pingora's service code has never caused a crash across a few hundred trillion requests.
5. **Flexibility**: Its NGINX-like programming model made adding HTTP/2 upstream support quick, which enabled gRPC.
6. **Why not patch NGINX**: It was hard to extend, C is memory-unsafe, and Lua was slower, so Cloudflare built from scratch.
