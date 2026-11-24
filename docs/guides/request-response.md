# Request and Response Conventions

Rules that apply across every endpoint rather than to one in particular.

-----------
## JSON field naming

The API is defined in Protobuf. The reference pages list each field by its Protobuf name, which is
`snake_case` ([Protobuf style guide](https://protobuf.dev/programming-guides/style/)). The JSON
examples use the same fields in `camelCase`, the standard
[Protobuf JSON mapping](https://protobuf.dev/programming-guides/json/). Both name the same field.

| Reference table | JSON |
|-----------------|------|
| `robot_id` | `robotId` |
| `x_meters` | `xMeters` |
| `heading_radians` | `headingRadians` |

Which form you see depends on where the JSON is going.

| Where | Naming | Example |
|-------|--------|---------|
| REST request bodies | `camelCase` or `snake_case`, both accepted | `robotId` or `robot_id` |
| REST response bodies | `camelCase` | `robotId`, `chargePercent` |
| Delivered webhook bodies | `snake_case` | `robot_id`, `charge_percent` |

!!! warning "Webhook deliveries are the exception"
    The webhook *management* endpoints (create, list, delete) use `camelCase` like every other
    endpoint, but the body Bear **delivers to your endpoint** uses the Protobuf names. Build your
    receiver against `snake_case` keys. See [Webhooks](../v1.3/resources/Webhooks.md).

Message type names such as `Pose` or `Goal` never appear in JSON; only field names do. For example,
the `pose` field of a `Goal` is written as `"pose": { ... }`.

gRPC clients use the field names of the code generated from the `.proto` files, so this section
applies only when you send or read JSON.
