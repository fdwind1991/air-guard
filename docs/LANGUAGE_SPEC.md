# Compact AIR Language

Supported declarations are `module`, enum shorthand, record shorthand, and function contracts.

```air
module business.v1
Status = draft | active | archived
Item(id: uuid, status: Status)
approve(Item item) -> Item
  pure
  ensures result.status == active
  example ok:
    item.id = "11111111-1111-1111-1111-111111111111"
    item.status = draft
    => status = active
```

Primitive types: `string`, `int`, `decimal`, `bool`, `uuid`, `email`, `date`, `datetime`, `money`.

Composite types: `list<Type>` and `optional<Type>`.

Effects: `pure`, `reads:<resource>`, `writes:<resource>`, and `calls:<resource>`. `pure` cannot be combined with side effects.

Constraints support comparisons, chained comparisons, boolean logic, membership, path access, string/int/decimal/bool literals, lists, `len(path)`, and validators like `value matches email`.
