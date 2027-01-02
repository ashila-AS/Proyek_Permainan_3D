using Godot;

public partial class PenjagaPatroli : Path3D
{
	// Penjaga muncul saat sisa waktu tinggal sekian detik
	[Export] public float DetikMuncul = 3.0f;

	// Titik awal (pintu) dan titik akhir (tengah ruangan)
	[Export] public Vector3 Awal = new Vector3(0, 0, 5);
	[Export] public Vector3 Akhir = new Vector3(0, 0, 0);

	// Khusus uji: hitung mundur sendiri tanpa menunggu GameState
	[Export] public bool ModeUji = false;
	[Export] public float WaktuUji = 8.0f;

	private PathFollow3D _pengikut;
	private float _sisaUji;

	public override void _Ready()
	{
		AddToGroup("penjaga_patroli");
		_pengikut = GetNode<PathFollow3D>("Pengikut");
		_pengikut.Loop = false;

		// Jalur lurus dari pintu ke tengah ruangan
		Curve = new Curve3D();
		Curve.AddPoint(Awal);
		Curve.AddPoint(Akhir);

		Sembunyikan();
		_sisaUji = WaktuUji;
	}

	public override void _Process(double delta)
	{
		if (!ModeUji) return;
		_sisaUji -= (float)delta;
		PerbaruiSisaWaktu(_sisaUji);
		if (_sisaUji < -2f) _sisaUji = WaktuUji;   // ulang terus supaya mudah dilihat
	}

	// Dipanggil dengan sisa waktu patroli (dalam detik)
	public void PerbaruiSisaWaktu(double sisa)
	{
		if (sisa > DetikMuncul)
		{
			Sembunyikan();            // masih lama, penjaga belum muncul
		}
		else if (sisa <= 0)
		{
			Visible = true;
			_pengikut.ProgressRatio = 1f;   // waktu habis, penjaga di ujung jalur
		}
		else
		{
			Visible = true;
			// 3 detik terakhir: posisi 0% (pintu) sampai 100% (tengah ruangan)
			_pengikut.ProgressRatio = 1f - (float)(sisa / DetikMuncul);
		}
	}

	// Penjaga disembunyikan dan dikembalikan ke pintu
	public void Sembunyikan()
	{
		Visible = false;
		_pengikut.ProgressRatio = 0f;
	}
}
