using Godot;

public partial class Player : CharacterBody3D
{
	// ===== Angka yang bisa diubah di Inspector =====
	[Export] public float KecepatanJalan = 4.0f;      // meter per detik
	[Export] public float KecepatanLari = 6.0f;       // meter per detik
	[Export] public float SensitivitasTetikus = 0.002f;
	[Export] public bool BolehLompat = false;         // centang kalau mau bisa lompat
	[Export] public float KekuatanLompat = 4.5f;
	
	// Sinyal langkah kaki: dikirim tiap pemain melangkah, berisi jenis lantainya
	[Signal] public delegate void LangkahKakiEventHandler(string permukaan);
	// Berapa meter berjalan sampai dihitung satu langkah
	[Export] public float JarakPerLangkah = 2.0f;

	// ===== Variabel penyimpan =====
	private Node3D _kepala;          // node "Head", tempat kamera
	private float _sudutMenengadah = 0f;  // sudut kepala naik/turun saat ini
	private const float Gravitasi = 9.8f; // tarikan ke bawah
	private RayCast3D _sinar;        // sinar bidik dari kamera
	private Label _labelPetunjuk;    // teks "Tekan E ..." di layar
	private Node _sasaran;           // objek interaktif yang sedang dibidik
	private RayCast3D _sinarLantai;
	private float _jarakTempuh = 0f;
	
	// Dijalankan sekali saat game mulai
	public override void _Ready()
	{
		_kepala = GetNode<Node3D>("Head");
		_sinar = GetNode<RayCast3D>("Head/Camera3D/RayCast3D");
		_labelPetunjuk = GetNode<Label>("CanvasLayer/Petunjuk");
		_sinarLantai = GetNode<RayCast3D>("SinarLantai");
		Input.MouseMode = Input.MouseModeEnum.Captured; // sembunyikan kursor
	}

	// Dijalankan setiap ada gerakan tetikus atau tombol ditekan
	public override void _UnhandledInput(InputEvent @event)
	{
		// Kalau tetikus sedang bebas (setelah Esc), klik layar menangkapnya lagi
		// supaya pemain bisa menoleh kembali
		if (@event is InputEventMouseButton klik && klik.Pressed
			&& Input.MouseMode != Input.MouseModeEnum.Captured)
		{
			Input.MouseMode = Input.MouseModeEnum.Captured;
			return;
		}
		// Kalau tetikus bergerak, putar pandangan
		if (@event is InputEventMouseMotion gerakan
			&& Input.MouseMode == Input.MouseModeEnum.Captured)
		{
			// Tetikus kiri/kanan: putar seluruh badan pemain
			RotateY(-gerakan.Relative.X * SensitivitasTetikus);

			// Tetikus atas/bawah: miringkan kepala,
			// dibatasi maksimal 85 derajat ke atas dan ke bawah
			_sudutMenengadah = Mathf.Clamp(
				_sudutMenengadah - gerakan.Relative.Y * SensitivitasTetikus,
				Mathf.DegToRad(-85f), Mathf.DegToRad(85f));
			_kepala.Rotation = new Vector3(_sudutMenengadah, 0f, 0f);
		}

		// Sementara: tombol Esc memunculkan kursor lagi
		if (@event is InputEventKey tombol && tombol.Pressed && tombol.Keycode == Key.Escape)
		{
			Input.MouseMode = Input.MouseModeEnum.Visible;
		}
		// Tombol E: pakai objek yang sedang dibidik
		if (@event.IsActionPressed("interact") && _sasaran != null)
		{
			_sasaran.Call("Interact", this);
		}
	}

	// Dijalankan terus-menerus, untuk urusan gerak badan
	public override void _PhysicsProcess(double delta)
	{
		CekSasaran(); // cek apa yang sedang dibidik

		// 1. Baca tombol arah: hasilnya kiri/kanan dan maju/mundur
		Vector2 arahTombol = Input.GetVector("move_left", "move_right",
											 "move_forward", "move_back");

		// 2. Kalau Shift ditekan, pakai kecepatan lari. Kalau tidak, jalan.
		float kecepatan;
		if (Input.IsActionPressed("sprint"))
			kecepatan = KecepatanLari;
		else
			kecepatan = KecepatanJalan;

		// 3. Ubah arah tombol jadi arah di dunia 3D,
		//    mengikuti ke mana pemain sedang menghadap
		Vector3 arahGerak = Transform.Basis * new Vector3(arahTombol.X, 0f, arahTombol.Y);

		// 4. Atur kecepatan ke depan, belakang, dan samping
		Vector3 v = Velocity;
		v.X = arahGerak.X * kecepatan;
		v.Z = arahGerak.Z * kecepatan;

		// 5. Atur kecepatan naik-turun
		if (IsOnFloor())
		{
			v.Y = 0f; // di lantai, tidak jatuh
			if (BolehLompat && Input.IsActionJustPressed("jump"))
				v.Y = KekuatanLompat; // lompat
		}
		else
		{
			v.Y -= Gravitasi * (float)delta; // di udara, jatuh makin cepat
		}

		// 6. Terapkan gerakan (juga menjaga pemain tidak menembus dinding)
		Velocity = v;
		MoveAndSlide();
		CekLangkahKaki((float)delta);
	}
	
	// Menghitung jarak yang ditempuh, lalu mengirim sinyal tiap beberapa meter
	private void CekLangkahKaki(float delta)
	{
		// Kalau tidak menapak lantai, jangan hitung
		if (!IsOnFloor())
		{
			_jarakTempuh = 0f;
			return;
		}

		// Kecepatan mendatar saja (naik-turun tidak dihitung)
		float kecepatanMendatar = new Vector2(Velocity.X, Velocity.Z).Length();

		// Kalau diam, langkah di-reset
		if (kecepatanMendatar < 0.1f)
		{
			_jarakTempuh = 0f;
			return;
		}

		_jarakTempuh += kecepatanMendatar * delta;

		if (_jarakTempuh >= JarakPerLangkah)
		{
			_jarakTempuh = 0f;
			string permukaan = CariPermukaan();
			GD.Print("Langkah: " + permukaan);   // untuk uji, boleh dihapus nanti
			EmitSignal(SignalName.LangkahKaki, permukaan);
		}
	}

	// Membaca nama grup lantai yang diinjak
	private string CariPermukaan()
	{
		if (_sinarLantai.IsColliding())
		{
			Node benda = _sinarLantai.GetCollider() as Node;
			while (benda != null)
			{
				if (benda.IsInGroup("lantai_karpet")) return "lantai_karpet";
				if (benda.IsInGroup("lantai_marmer")) return "lantai_marmer";
				benda = benda.GetParent();   // cek induknya juga
			}
		}
		return "lantai_marmer";   // cadangan kalau lantai belum diberi grup
	}

	// Cek apa yang sedang dibidik, lalu tampilkan teks petunjuknya
	private void CekSasaran()
	{
		_sasaran = null;
		_labelPetunjuk.Text = "";

		if (_sinar.IsColliding())
		{
			Node objek = _sinar.GetCollider() as Node;
			if (objek != null && objek.IsInGroup("interactable"))
			{
				_sasaran = objek;
				_labelPetunjuk.Text = objek.Get("TeksPetunjuk").AsString();
			}
		}
	}
}
