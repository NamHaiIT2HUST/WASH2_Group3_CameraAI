# Thiết lập Kanban cho SafeSight Edge (Phase 0 trong docs/ROADMAP.md).
#   1. Đóng các issue còn mở của đề tài cũ EndoLens (lý do: not planned)
#   2. Tạo / cập nhật label
#   3. Tạo milestone A3 – A7 theo hạn nộp trên LMS
#   4. Tạo issue cho Phase 1 – 5 (bỏ qua issue đã tồn tại cùng tiêu đề)
#   5. Đổi tên Project board, thêm issue vào cột Todo
#   6. (Tùy chọn) Cho phép admin bypass branch protection: thêm -AllowAdminBypass
#
# Chạy từ thư mục gốc repo:
#   powershell -ExecutionPolicy Bypass -File scripts\setup_kanban.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\setup_kanban.ps1 -AllowAdminBypass
#
# Yêu cầu: gh CLI (winget install GitHub.cli), đã chạy "gh auth login" và "gh auth refresh -s project".
# Chạy lại nhiều lần an toàn: issue, milestone đã có sẽ được bỏ qua.

param(
    [switch]$AllowAdminBypass,
    [int]$ProjectNumber = 1
)

$Owner = "NamHaiIT2HUST"
$Repo = "$Owner/WASH2_Group3_CameraAI"
$Me = $Owner
$ErrorActionPreference = "Stop"
# Đọc đúng tiếng Việt từ output của gh
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$utf8 = New-Object System.Text.UTF8Encoding $false
$tmp = Join-Path $env:TEMP "safesight-kanban"
New-Item -ItemType Directory -Force $tmp | Out-Null

function Check([string]$step) {
    if ($LASTEXITCODE -ne 0) { Write-Host "LỖI ở bước: $step" -ForegroundColor Red; exit 1 }
}

gh auth status | Out-Null; Check "gh auth status (hãy chạy: gh auth login)"

# ---------- 1. Đóng issue EndoLens ----------
Write-Host "`n[1/6] Đóng issue của đề tài cũ EndoLens..." -ForegroundColor Cyan
$oldIssues = @(25, 26, 27, 28, 29, 36)
$comment = "Đóng do nhóm chuyển đề tài sang SafeSight Edge ngày 19/12/2026 (xem docs/decisions/0001-pivot-to-safesight-edge.md). Toàn bộ EndoLens được lưu ở tag archive/endolens."
foreach ($n in $oldIssues) {
    $state = gh issue view $n --repo $Repo --json state --jq ".state"; Check "view #$n"
    if ($state -eq "OPEN") {
        gh issue close $n --repo $Repo --reason "not planned" --comment $comment | Out-Null; Check "close #$n"
        Write-Host "  Đã đóng #$n"
    } else {
        Write-Host "  #$n đã đóng từ trước"
    }
}

# ---------- 2. Label ----------
Write-Host "`n[2/6] Tạo / cập nhật label..." -ForegroundColor Cyan
$labels = @(
    @("setup",            "6e7781", "Hạ tầng repo, cấu hình, phần cứng"),
    @("docs",             "0969da", "Tài liệu, báo cáo"),
    @("feature",          "1a7f37", "Tính năng ứng dụng"),
    @("data",             "d4a72c", "Dataset, ánh xạ lớp, gán nhãn"),
    @("model",            "8250df", "Huấn luyện, đánh giá, tối ưu mô hình"),
    @("ui",               "e85aad", "Giao diện, dashboard"),
    @("bug",              "d1242f", "Lỗi"),
    @("priority: high",   "b60205", "Ưu tiên cao"),
    @("priority: medium", "fbca04", "Ưu tiên trung bình"),
    @("priority: low",    "c2e0c6", "Ưu tiên thấp")
)
foreach ($l in $labels) {
    gh label create $l[0] --repo $Repo --color $l[1] --description $l[2] --force | Out-Null; Check "label $($l[0])"
}

# ---------- 3. Milestone ----------
Write-Host "`n[3/6] Tạo milestone A3 – A7..." -ForegroundColor Cyan
# Hạn 23:59 giờ Việt Nam = 16:59 UTC
$milestones = @(
    @{ t = "A3 – Prototype v0.1";             due = "2026-12-19T16:59:00Z"; d = "Phase 1: mô hình PPE đầu tiên + demo webcam" },
    @{ t = "A4 – Tích hợp end-to-end";        due = "2026-12-26T16:59:00Z"; d = "Phase 2: camera → cảnh báo → dashboard" },
    @{ t = "A5 – Tối ưu edge & benchmark";    due = "2027-01-02T16:59:00Z"; d = "Phase 3: INT8, độ trễ, ngưỡng theo ngân sách báo động" },
    @{ t = "A6 – Độ bền & người dùng";        due = "2027-01-09T16:59:00Z"; d = "Phase 4: độ bền, báo động giả, thử nghiệm người dùng" },
    @{ t = "A7 – Release v1.0 & Demo Day";    due = "2027-01-23T16:59:00Z"; d = "Phase 5: model card, write-up, video, dry-run" }
)
$existing = gh api "repos/$Repo/milestones?state=all&per_page=100" --jq ".[].title"; Check "list milestones"
foreach ($m in $milestones) {
    if ($existing -contains $m.t) { Write-Host "  Đã có: $($m.t)"; continue }
    gh api -X POST "repos/$Repo/milestones" -f title="$($m.t)" -f due_on="$($m.due)" -f description="$($m.d)" | Out-Null; Check "milestone $($m.t)"
    Write-Host "  Đã tạo: $($m.t)"
}

# ---------- 4. Issue ----------
Write-Host "`n[4/6] Tạo issue theo ROADMAP..." -ForegroundColor Cyan
$M3 = $milestones[0].t; $M4 = $milestones[1].t; $M5 = $milestones[2].t; $M6 = $milestones[3].t; $M7 = $milestones[4].t
$issues = @(
    # Phase 1 – A3
    @{ t = "Đổi LICENSE sang AGPL-3.0"; l = "setup,priority: high"; m = $M3; r = "1.0"
       g = "Ultralytics dùng AGPL-3.0, repo đang ghi MIT."
       d = @("LICENSE là AGPL-3.0", "README cập nhật dòng licence và ghi chú trọng số huấn luyện trên SH17 chỉ dùng phi thương mại") },
    @{ t = "EDA Construction-PPE và bộ lớp chung configs/classes.yaml"; l = "data,priority: high"; m = $M3; r = "1.1, 1.2"
       g = "Hiểu dữ liệu và chốt bộ lớp của dự án."
       d = @("notebooks/01_eda.ipynb: số ảnh, số đối tượng mỗi lớp, kích thước hộp, 20 ảnh mẫu", "configs/classes.yaml: person, helmet, no_helmet, vest, no_vest, gloves, goggles, forklift", "Ghi nhận mất cân bằng lớp và lỗi nhãn") },
    @{ t = "Tập test tách theo nguồn từ video tự quay (~100 ảnh)"; l = "data,priority: high"; m = $M3; r = "1.2, 3.4"
       g = "Tránh mAP bị thổi phồng do rò rỉ dữ liệu giữa train và test."
       d = @("Video tự quay theo kịch bản, có phiếu đồng ý", "Trích khung, gán nhãn ~100 ảnh theo bộ lớp chung", "Không khung nào cùng video nằm trong train") },
    @{ t = "Huấn luyện baseline YOLO26n / YOLO26s trên Construction-PPE"; l = "model,priority: high"; m = $M3; r = "1.3"
       g = "Có mô hình phát hiện PPE đầu tiên."
       d = @("notebooks/02_train_colab.ipynb chạy được trên Colab/Kaggle", "Lưu best.pt ngoài repo, ghi link + cấu hình + commit hash") },
    @{ t = "Đánh giá AP theo lớp và phân tích 20 ca sai"; l = "model,priority: high"; m = $M3; r = "1.4"
       g = "Biết mô hình yếu ở đâu trước khi tích hợp."
       d = @("Bảng AP theo lớp, precision/recall, ma trận nhầm lẫn; so sánh n và s", "20 ca sai phân nhóm nguyên nhân (gồm lỗi nhãn dataset)", "Kết quả trong docs/experiments/a3-prototype.md") },
    @{ t = "detector.py và demo webcam detect.py"; l = "feature,priority: high"; m = $M3; r = "1.5"
       g = "Chạy mô hình + luật an toàn trên webcam."
       d = @("Detector trả về list[Detection], ánh xạ lớp theo classes.yaml", "detect.py vẽ hộp, vùng, cảnh báo, FPS", "Test bằng mô hình giả, CI không tải trọng số") },
    @{ t = "Báo cáo A3 và video demo"; l = "docs,priority: high"; m = $M3; r = "1.6"
       g = "Nộp A3."
       d = @("Video 1 – 2 phút: đội/bỏ mũ, mặc/cởi áo, vào vùng đánh dấu", "docs/experiments/a3-prototype.md hoàn chỉnh", "Nộp link lên LMS") },
    # Phase 2 – A4
    @{ t = "sources.py: nguồn camera thống nhất, tự kết nối lại"; l = "feature,priority: high"; m = $M4; r = "2.1"
       g = "Đọc webcam / file video / IP camera ổn định."
       d = @("Tự kết nối lại có giãn cách khi mất camera", "Báo trạng thái mất tín hiệu", "Test bằng file video ngắn") },
    @{ t = "Tracking ByteTrack, zones.yaml và công cụ vẽ vùng"; l = "feature,priority: high"; m = $M4; r = "2.2, 2.3"
       g = "Gắn track_id cho từng người và cấu hình vùng nguy hiểm theo camera."
       d = @("model.track với bytetrack.yaml; đếm số lần đổi ID trên video mẫu", "configs/zones.yaml + kiểm tra hợp lệ + test", "Công cụ vẽ đa giác lưu ra YAML") },
    @{ t = "machine.py và alerts.py: trạng thái máy và cảnh báo phân cấp"; l = "feature,priority: medium"; m = $M4; r = "2.4, 2.5"
       g = "Chỉ báo xâm nhập khi máy chạy; phân biệt nghiêm trọng / thông thường / cần người xem."
       d = @("Nút bật/tắt máy trên giao diện (MQTT là mở rộng)", "Còi + viền đỏ cho mức nghiêm trọng", "Test logic phân cấp") },
    @{ t = "events.py: nhật ký vi phạm SQLite và ảnh bằng chứng đã làm mờ"; l = "feature,priority: high"; m = $M4; r = "2.6"
       g = "Lưu vi phạm phục vụ duyệt và thống kê, bảo vệ quyền riêng tư."
       d = @("Bảng events theo schema trong ROADMAP", "Làm mờ đầu/mặt trước khi ghi đĩa", "Tự xóa sự kiện quá 30 ngày; test ghi/đọc/xóa") },
    @{ t = "app.py và dashboard Gradio 2 vai trò"; l = "ui,feature,priority: high"; m = $M4; r = "2.7"
       g = "Ghép toàn bộ pipeline và giao diện cho cán bộ an toàn / quản lý."
       d = @("Bỏ mũ trong vùng → cảnh báo ≤ 1 giây → sự kiện lên dashboard", "Nút xác nhận / bác bỏ cảnh báo", "Thống kê tuân thủ theo vùng/ca") },
    @{ t = "Mô hình v0.2: gộp SH17 (ánh xạ lớp) và theo dõi bằng MLflow"; l = "model,data,priority: medium"; m = $M4; r = "2.8"
       g = "Cải thiện mô hình bằng ảnh nhà máy."
       d = @("src/safesight/data/map_classes.py + test", "So sánh v0.2 với v0.1 trên cùng tập test", "Thí nghiệm ghi trong MLflow") },
    @{ t = "Tài liệu nền SafeSight: dataset card, data policy, architecture + BOM"; l = "docs,priority: medium"; m = $M4; r = "2.9"
       g = "Thay tài liệu A1/A2 của EndoLens bằng bản cho đề tài mới."
       d = @("docs/dataset_card.md", "docs/data_policy.md theo Luật 91/2025/QH15 và NĐ 356/2025/NĐ-CP", "docs/architecture.md có sơ đồ, điểm dữ liệu nhạy cảm, BOM") },
    # Phase 3 – A5
    @{ t = "Xuất mô hình ONNX / OpenVINO INT8 / NCNN và chọn backend"; l = "model,priority: high"; m = $M5; r = "3.1"
       g = "Chạy nhanh trên CPU edge."
       d = @("Lệnh xuất theo bảng mục 3.2 ROADMAP (quantize=8)", "detector.py nhận --backend", "mAP theo lớp trước/sau INT8") },
    @{ t = "benchmark.py và tối ưu pipeline đa luồng"; l = "model,feature,priority: high"; m = $M5; r = "3.2, 3.3"
       g = "Số đo độ trễ end-to-end đáng tin."
       d = @("20 khung khởi động + 200 khung đo; p50/p95, FPS, CPU, RAM", "Tách luồng đọc / suy luận / giao diện", "Bảng so sánh imgsz 480 và 640") },
    @{ t = "thresholds.py: ngưỡng theo ngân sách báo động và calibration"; l = "model,priority: medium"; m = $M5; r = "3.4"
       g = "Ngưỡng riêng từng lớp, độ tin cậy trung thực."
       d = @("Ngưỡng chọn trên val, báo cáo trên test", "Temperature scaling, ECE trước/sau INT8", "docs/experiments/a5-benchmark.md") },
    @{ t = "(Tùy chọn) Chạy trên Raspberry Pi 5 / Hailo-8L"; l = "setup,priority: low"; m = $M5; r = "3.1, mục 4"
       g = "Số đo trên phần cứng edge thật nếu mượn được."
       d = @("Pi 5 CPU: NCNN hoặc ExecuTorch", "Hailo: xuất format=hailo trong WSL2 Ubuntu 22.04", "Ghi kết quả vào báo cáo A5") },
    # Phase 4 – A6
    @{ t = "robustness.py và ma trận kịch bản khó"; l = "model,priority: high"; m = $M6; r = "4.1, 4.2"
       g = "Chứng minh mô hình chịu được điều kiện thật."
       d = @("Tập test biến đổi Albumentations, suy giảm ≤ 15%", "Đo theo ma trận kịch bản (khoảng cách, góc, che khuất, đánh lừa, ánh sáng)", "Ô yếu → dữ liệu bổ sung, mô hình v0.3") },
    @{ t = "Báo động giả/giờ, chạy 30 phút và xử lý lỗi"; l = "feature,bug,priority: high"; m = $M6; r = "4.3"
       g = "Hệ thống ổn định, người dùng tin được."
       d = @("≤ 2 báo động giả/giờ trên video ≥ 30 phút", "Chạy 30 phút không sập, log RAM/CPU", "Test tự động cho rút camera, khung hỏng, mất mô hình, đầy ổ đĩa") },
    @{ t = "Thử nghiệm người dùng và báo cáo A6"; l = "docs,ui,priority: high"; m = $M6; r = "4.5, 4.6"
       g = "Đo mức dễ dùng và tin tưởng."
       d = @("3 – 5 người, kịch bản duyệt 10 cảnh báo", "Thời gian duyệt, lỗi thao tác, tin tưởng, SUS ≥ 70", "docs/experiments/a6-robustness-user-test.md") },
    # Phase 5 – A7
    @{ t = "Model card và technical write-up"; l = "docs,priority: high"; m = $M7; r = "5.3"
       g = "Tài liệu phát hành v1.0."
       d = @("Model card: mục đích, dữ liệu, chỉ số theo lớp/điều kiện, giới hạn, rủi ro", "Technical write-up") },
    @{ t = "Đóng gói, peer review 15 phút và release v1.0"; l = "setup,priority: high"; m = $M7; r = "5.1, 5.2"
       g = "Người ngoài chạy được demo từ README."
       d = @("Feature freeze 10/01", "Script cài đặt một lệnh; trọng số tải từ GitHub Release", "Peer review bấm giờ ≤ 15 phút; GitHub Release v1.0") },
    @{ t = "Video 2 phút, bộ demo và dry-run Demo Day"; l = "docs,priority: high"; m = $M7; r = "5.4"
       g = "Sẵn sàng Demo Day."
       d = @("Video 2 phút", "Bộ demo: webcam, giá đỡ, mũ, áo phản quang, băng dán vùng nguy hiểm", "Kịch bản 3 phút + video dự phòng; dry-run 24/01") }
)

$openTitles = gh issue list --repo $Repo --state all --limit 300 --json title --jq ".[].title"; Check "list issues"
$urls = @()
$i = 0
foreach ($it in $issues) {
    $i++
    if ($openTitles -contains $it.t) { Write-Host "  Đã có: $($it.t)"; continue }
    $done = ($it.d | ForEach-Object { "- [ ] $_" }) -join "`n"
    $body = "**Mục trong ROADMAP:** $($it.r) ([docs/ROADMAP.md](https://github.com/$Repo/blob/main/docs/ROADMAP.md))`n`n**Mục tiêu:** $($it.g)`n`n**Tiêu chí hoàn thành**`n$done`n- [ ] Cập nhật checklist trong docs/ROADMAP.md"
    $f = Join-Path $tmp "issue$i.md"
    [IO.File]::WriteAllText($f, $body, $utf8)
    $url = gh issue create --repo $Repo --title $it.t --body-file $f --label $it.l --milestone $it.m --assignee $Me; Check "issue $($it.t)"
    Write-Host "  $url"
    $urls += $url
}

# ---------- 5. Project board ----------
Write-Host "`n[5/6] Cập nhật Project board #$ProjectNumber..." -ForegroundColor Cyan
gh project edit $ProjectNumber --owner $Owner --title "SafeSight Edge – Kanban" | Out-Null; Check "project rename"
$projectId = gh project view $ProjectNumber --owner $Owner --format json --jq ".id"; Check "project id"
$fieldsJson = gh project field-list $ProjectNumber --owner $Owner --format json; Check "field list"
$status = (($fieldsJson -join "`n") | ConvertFrom-Json).fields | Where-Object { $_.name -eq "Status" }
$todoId = ($status.options | Where-Object { $_.name -eq "Todo" }).id
foreach ($u in $urls) {
    $itemId = gh project item-add $ProjectNumber --owner $Owner --url $u --format json --jq ".id"; Check "item-add $u"
    if ($todoId) {
        gh project item-edit --id $itemId --project-id $projectId --field-id $status.id --single-select-option-id $todoId | Out-Null; Check "status $u"
    }
}

# ---------- 6. Admin bypass (tùy chọn) ----------
if ($AllowAdminBypass) {
    Write-Host "`n[6/6] Cho phép admin bypass branch protection trên main..." -ForegroundColor Cyan
    gh api -X DELETE "repos/$Repo/branches/main/protection/enforce_admins" | Out-Null; Check "enforce_admins off"
    Write-Host "  Admin push thẳng lên main được; người khác vẫn phải qua PR + CI."
} else {
    Write-Host "`n[6/6] Bỏ qua thay đổi branch protection (thêm -AllowAdminBypass nếu muốn push thẳng lên main)."
}

Write-Host "`nXONG!" -ForegroundColor Green
Write-Host "Project board: https://github.com/users/$Owner/projects/$ProjectNumber"
Write-Host "Milestones:    https://github.com/$Repo/milestones"
Write-Host "Issues:        https://github.com/$Repo/issues"
