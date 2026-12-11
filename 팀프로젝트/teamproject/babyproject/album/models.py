from django.db import models


class FamilyMember(models.Model):
    # 상태값: (DB에 저장되는 값, 화면에 보이는 이름)
    STATUS_CHOICES = [
        ('wait', '대기'),
        ('ok', '승인'),
        ('no', '거절'),
        ('out', '내보냄'),
    ]

    fm_id = models.BigAutoField(primary_key=True)
    group = models.ForeignKey(
        'FamilyGroup',                 # 같은 파일 위쪽에 정의된 모델
        on_delete=models.CASCADE,      # 그룹이 없어지면 구성원도 삭제
        related_name='members',        # group.members.all() 로 조회
    )
    member = models.ForeignKey(
        'accounts.Member',             # ← 팀원 앱 이름으로 바꾸기
        on_delete=models.CASCADE,
        related_name='family_memberships',
    )
    relation = models.CharField(max_length=20)   # 외할머니, 이모 등
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='wait')

    # 권한 4개 (기본 권한은 True, 올리기만 False)
    perm_album_view = models.BooleanField(default=True)
    perm_album_upload = models.BooleanField(default=False)
    perm_record_view = models.BooleanField(default=True)
    perm_allergy_view = models.BooleanField(default=True)

    joined_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'family_member'                 # ERD 테이블 이름 그대로
        unique_together = [('group', 'member')]    # 같은 그룹에 같은 사람 두 번 불가

    def __str__(self):
        return f'{self.relation} ({self.get_status_display()})'