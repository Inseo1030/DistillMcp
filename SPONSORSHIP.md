# MFMAT R&D Sponsorship & Early-Access Priority Program

<div align="center">
  <img src="assets/brand/banner.svg" alt="MFMAT — Multi-Fundamental Matrix" width="720" />
</div>

Support ongoing research and clean-room engineering for **MFMAT (*Multi-Fundamental Matrix*)** — covering directional `micro -> macro`, `macro -> micro`, cross-fundamental slope matrices, shrinkage correlation matrices (`[-1, +1]`), and zero-price point-in-time / vintage CI hygiene gates.

- **GitHub Sponsors**: [`https://github.com/sponsors/Inseo1030`](https://github.com/sponsors/Inseo1030)
- **B2B Founding Design-Partner Pilot Inquiries**: [`https://github.com/Inseo1030/MFMAT/issues`](https://github.com/Inseo1030/MFMAT/issues)

## 1. Sponsorship & Founding Partner Tiers

| Tier | Channel & Contribution | Runtime Tier (`X-Tenant-Tier`) | Immediate Open-Source & Sandbox Perks | Upcoming Model Early-Access & Priority Processing |
|---|---|---|---|---|
| **S1. OSS Backer** | GitHub Sponsors (`$9 / mo`) | `community` | Sponsor badge, release-note acknowledgment, priority issue triage on `mfmat-sdk` & `mfmat-ci-gate` | `standard` queue lane; monthly R&D roadmap notes |
| **S2. R&D Supporter** | GitHub Sponsors (`$29 / mo`) | `supporter` | S1 perks + 1 hosted pilot sandbox token upon pilot opening (300 monthly audits & GA matrix queries) | `standard` queue lane; voting input on next public-domain fundamental axes |
| **S3. Priority Preview Sponsor** | GitHub Sponsors (`$99 / mo`) | `early_access_sponsor` | S2 perks + **up to 3 scoped/rotatable tokens** (`token_id` split for CI & AI agents; 2,000 shared monthly calls) + `/v1/batch` multi-request batching | **Priority Preview Access (`allow_preview_models=true` / `X-Preview-Access: enabled`)** to upcoming `release_stage="preview"` models + **Dedicated `priority` Concurrency Lane (`X-Priority-Lane: priority`)** |
| **P1. B2B Founding Design Partner** | Written B2B Order Form + Tax Invoice (Stage 1 Pilot) | `design_partner` | **Up to 10 rotatable multi-tokens** (15,000 shared monthly calls), onboarding workshop, custom cross-fundamental axis validation, and **12-Month Founding Rate Lock** | **30–60 Day Earliest Preview Access** to next-generation models + **Top `priority` Queue Weight** + enterprise on-premise license credit |

## 2. How Priority Access & Priority Processing Work in `v0.4.0`

Priority privileges are enforced deterministically at the API protocol boundary (`mfmat-quality-api` `v0.4.0` & `mfmat-sdk` `v0.4.0`):

1. **Upcoming Preview Model Gate (`release_stage="preview"`)**: Pre-release multi-fundamental slope and correlation snapshots published to the catalog carry `release_stage="preview"`. Standard tokens see preview models listed in `available_matrices` (`accessible=false`) and receive `HTTP 403` with zero quota deduction if queried directly, whereas `early_access_sponsor` and `design_partner` tokens unlock them immediately (`X-Preview-Access: enabled`).
2. **Reserved Priority Concurrency Lane (`X-Priority-Lane: priority`)**: The serving gateway reserves dedicated concurrency slots exclusively for `priority` lane tokens so burst traffic on the `standard` lane cannot starve sponsor or partner CI pipelines and AI agents.
3. **Multi-Token Shared Quota Pool**: Sponsors and partners in S3/P1 can mint separate tokens for GitHub Actions CI (`token_id="team-ci"`) and agent workers (`token_id="team-agent"`) sharing a single fair quota and `Idempotency-Key` ledger.

## 3. 한국어 안내 — 개발 후원 및 차기 모델 우선 접근·우선 처리 프로그램

**MFMAT**의 차세대 멀티펀더멘털(매크로↔마이크로, 이종 펀더멘털 교차 탄력성, 수축 상관행렬) 연구·개발 자금 후원과 기업용 파운딩 파트너 실증 프로그램 안내입니다.

- **차기 릴리즈 모델 우선 접근 및 우선 처리 보장**: `S3 Priority Preview Sponsor`(`$99/월`) 및 `P1 B2B 파운딩 설계 파트너`(기업 간 개별 이용허락 주문서·전자세금계산서 정산)에게는 수개월 내 정식 전환될 차기 모델 스냅샷(`release_stage="preview"`)을 선행 열람할 수 있는 `allow_preview_models=true` 권한과, 일반 트래픽 포화 시에도 전용 처리 슬롯을 배정받는 `X-Priority-Lane: priority` 우선 처리 레인, 그리고 용도별 멀티 토큰 발급 권한이 부여됩니다.
- **투명한 법적·운영상 고지**:
  1. 본 후원 및 파운딩 패스는 순수 소프트웨어 개발 유지보수 후원 및 비자문용 API·프리뷰 열람권 제공 프로그램이며, **지분·수익배분·배당·원금보장·토큰/NFT 발행이나 금융투자자문·매매신호 제공을 일절 포함하지 않습니다.**
  2. 로컬 합성 미리보기(`python -m mfmat_sdk.mcp_bridge --demo-local` 및 `mfmat-ci-gate --demo-local`)는 후원 여부와 무관하게 누구나 무료(`Apache-2.0`)로 즉시 사용할 수 있습니다.
  3. 호스팅 샌드박스·프리뷰 토큰은 파일럿 개통 일정 및 개별 확인 절차에 따라 발급되며(자동 웹훅 과금 미운영), 연구 검증 결과에 따라 차기 프리뷰 모델의 세부 지표 축이나 정식 승격 일정은 조정될 수 있습니다.
