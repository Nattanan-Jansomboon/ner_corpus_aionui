# Cross-Reference Patterns — Sports / Tech Domain

Session-specific wiring patterns observed during ingest sessions. These patterns apply to documents about competitive gaming, international sports events, sports injury tech, athletic equipment, and academic sports research.

ใช้ 11 type ของ schema.org (Place, Organization, Event, Product, CreativeWork, ...) ไม่มีหน้า DATE แล้ว — วันที่เขียนใน `บริบทที่พบ` เท่านั้น

## Pattern 1: City ↔ Event (Host City)

When an event is named after a city, wire both directions.

```
Place/หางโจว.md:
  [Cross-references]
  - [[Entity_type/Event/เอเชียนเกมส์หางโจว2023]]

Event/เอเชียนเกมส์หางโจว2023.md:
  [Cross-references]
  - [[Entity_type/Event/เอเชียนเกมส์]]
  - [[Entity_type/Place/หางโจว]]
```

## Pattern 2: City ↔ Institution (Location)

When an organization is located in a city, wire both directions.

```
Place/เซี่ยงไฮ้.md:
  [Cross-references]
  - [[Entity_type/Organization/มหาวิทยาลัยกีฬาเซี่ยงไฮ้]]

Organization/มหาวิทยาลัยกีฬาเซี่ยงไฮ้.md:
  [Cross-references]
  - [[Entity_type/Organization/ศูนย์วิจัยกีฬาอิเล็กทรอนิกส์มหาวิทยาลัยกีฬาเซี่ยงไฮ้]]
  - [[Entity_type/Place/เซี่ยงไฮ้]]
```

## Pattern 3: Parent Organization ↔ Subunit Organization

When a university has a research center, wire both directions.

```
Organization/มหาวิทยาลัยกีฬาเซี่ยงไฮ้.md:
  [Cross-references]
  - [[Entity_type/Organization/ศูนย์วิจัยกีฬาอิเล็กทรอนิกส์มหาวิทยาลัยกีฬาเซี่ยงไฮ้]]

Organization/ศูนย์วิจัยกีฬาอิเล็กทรอนิกส์มหาวิทยาลัยกีฬาเซี่ยงไฮ้.md:
  [Cross-references]
  - [[Entity_type/Organization/มหาวิทยาลัยกีฬาเซี่ยงไฮ้]]
```

## Pattern 4: Game ↔ Championship (CreativeWork ↔ Event)

When a game has a competition that features it, wire both directions.
เกมเป็น CreativeWork (subtype `VideoGame`) ตามที่ผู้ใช้ตัดสิน 2026-11-20

```
CreativeWork/League_of_Legends.md:
  [Cross-references]
  - [[Entity_type/Event/การแข่งขันเวิลด์แชมเปียนชิพ League of Legends]]

Event/การแข่งขันเวิลด์แชมเปียนชิพ League of Legends.md:
  [Cross-references]
  - [[Entity_type/CreativeWork/League_of_Legends]]
```

## Pattern 5: Team ↔ Participating Organization

When an organization participates in an event, wire both directions.

```
Organization/EDG.md:
  [Cross-references]
  - [[Entity_type/Organization/ทีมจีน]]
  - [[Entity_type/Event/การแข่งขันเวิลด์แชมเปียนชิพ League of Legends]]

Event/การแข่งขันเวิลด์แชมเปียนชิพ League of Legends.md:
  [Cross-references]
  - [[Entity_type/CreativeWork/League_of_Legends]]
  - [[Entity_type/Organization/EDG]]
```

## Pattern 6: Generic Event ↔ Specific Instance

When a specific instance of an event (e.g. 2023 Hangzhou Asian Games) is a sub-event of a generic event (Asian Games), wire both.

```
Event/เอเชียนเกมส์.md:
  [Cross-references]
  - [[Entity_type/Event/เอเชียนเกมส์หางโจว2023]]

Event/เอเชียนเกมส์หางโจว2023.md:
  [Cross-references]
  - [[Entity_type/Event/เอเชียนเกมส์]]
  - [[Entity_type/Place/หางโจว]]
```

## Pattern 7: Manufacturer ↔ R&D Lab

When a company has an internal research or development lab, wire both directions.

```
Organization/ไนกี้.md:
  [Cross-references]
  - [[Entity_type/Organization/ห้องปฏิบัติการวิจัยด้านกีฬาของไนกี้]]

Organization/ห้องปฏิบัติการวิจัยด้านกีฬาของไนกี้.md:
  [Cross-references]
  - [[Entity_type/Organization/ไนกี้]]
```

## Pattern 8: Product ↔ Manufacturer (Brand)

When a product is manufactured or branded by a specific company, wire both directions. Note that this forms a triangle with Pattern 7: the manufacturer sits between its products and its labs.

```
Product/Nike_Vaporfly.md:
  [Cross-references]
  - [[Entity_type/Organization/ไนกี้]]

Organization/ไนกี้.md:
  [Cross-references]
  - [[Entity_type/Product/Nike_Vaporfly]]
  - [[Entity_type/Organization/ห้องปฏิบัติการวิจัยด้านกีฬาของไนกี้]]
```

## Pattern 9: Context-dependent term pair

คำศัพท์ Intangible สองคำที่ความหมายใกล้กันแต่บริบทต่างกัน (แทนการแยก domain เดิม) ให้ wire ทั้งสองทาง

```
Intangible/อุปกรณ์สวมใส่อัจฉริยะ.md:
  [Cross-references]
  - [[Entity_type/Intangible/อุปกรณ์สวมใส่ได้]]

Intangible/อุปกรณ์สวมใส่ได้.md:
  [Cross-references]
  - [[Entity_type/Intangible/อุปกรณ์สวมใส่อัจฉริยะ]]
```

## When to Wire

Wire cross-references at **entity creation time** for any entity that shares a semantic relationship with another entity in the same batch. The nine patterns above cover 95% of sports/tech domain documents. For other domains, use analogous relations:

| Domain | City ↔ Event | Parent ↔ Subunit | Product ↔ Manufacturer |
|--------|-------------|------------------|----------------------|
| Tech | Office ↔ Conference | Company ↔ Division | Platform ↔ Developer |
| Finance | City ↔ Summit | Bank ↔ Branch | App ↔ Publisher |
| Healthcare | City ↔ Symposium | Hospital ↔ Department | Drug ↔ Pharma Co. |
| Sports | City ↔ Competition | Sports Assoc. ↔ Institute | Equipment ↔ Brand |
