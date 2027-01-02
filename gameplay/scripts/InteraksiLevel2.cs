using System;
using System.Collections.Generic;
using Godot;

// Level 2: ronde hafalan (dipakai juga oleh Level 3)
public partial class Interaksi
{
	private const string AsetPenjaga = "res://assets/Rainissa/glb/rangka_penjaga.glb";

	public event Action LevelKeluar;

	private float _lamaHafal;
	private float _sisaHafal;
	private float _sisaWaktu;
	private bool _menghafal;
	private CanvasLayer _popup;

	private void SiapkanLevel2()
	{
		_level = 2;
		_jumlah = 5;
		_lamaHafal = 10;
		_sisaWaktu = 45;
		SiapkanRondeHafalan();
	}

	private void SiapkanRondeHafalan()
	{
		AcakPosisi();

		TampilkanPopup(
			"LEVEL " + _level,
			"Hafalkan posisinya selama " + _lamaHafal + " detik.\nLalu kembalikan "
				+ _jumlah + " benda yang hilang dalam " + _sisaWaktu + " detik.",
			"Start",
			MulaiHafalan,
			bisaKeluar: true
		);
	}

	private void MulaiHafalan()
	{
		_sisaHafal = _lamaHafal;
		_menghafal = true;
		Pesan("Hafalkan posisinya!", Colors.Gold);
	}

	private void ProsesWaktu(float delta)
	{
		if (_menghafal)
		{
			_sisaHafal -= delta;
			_jam.Text = "Hafalkan: " + Mathf.CeilToInt(Mathf.Max(_sisaHafal, 0));
			_jam.Modulate = Colors.Gold;

			if (_sisaHafal <= 0)
			{
				_menghafal = false;
				Mulai();
			}

			return;
		}

		if (!_mulai || _selesai || _level == 1)
		{
			return;
		}

		_sisaWaktu -= delta;
		_jam.Text = "Waktu: " + Mathf.CeilToInt(Mathf.Max(_sisaWaktu, 0));
		_jam.Modulate = _sisaWaktu <= 10 ? Colors.Red : Colors.White;

		if (_sisaWaktu <= 0)
		{
			_selesai = true;
			Pesan("Waktu habis!", Colors.Red);
			PenjagaLewat();
		}
	}

	private void AcakPosisi()
	{
		Node akar = GetTree().CurrentScene;
		List<SlotLukisan> slot = SemuaSlotTerisi();
		var benda = new List<Lukisan>();
		var papan = new List<Node3D>();

		foreach (SlotLukisan s in slot)
		{
			benda.Add(s.Isi);
			papan.Add(CariPapan(akar, s));
		}

		var tujuan = new List<SlotLukisan>(slot);
		Acak(tujuan);

		// ingat letak papan terhadap slotnya sebelum dipindah
		var jarakPapan = new List<Transform3D>();

		for (int i = 0; i < benda.Count; i++)
		{
			Transform3D jarak = Transform3D.Identity;

			if (papan[i] != null)
			{
				jarak = slot[i].GlobalTransform.AffineInverse()
					* papan[i].GlobalTransform;
			}

			jarakPapan.Add(jarak);
		}

		for (int i = 0; i < benda.Count; i++)
		{
			Pindah(benda[i], tujuan[i].Titik);
		}

		for (int i = 0; i < benda.Count; i++)
		{
			tujuan[i].IdBenar = benda[i].Id;

			if (papan[i] == null)
			{
				continue;
			}

			// papan ikut pindah bersama bendanya
			if (papan[i].GetParent() is SlotLukisan)
			{
				papan[i].Reparent(tujuan[i], false);
			}

			papan[i].GlobalTransform = tujuan[i].GlobalTransform * jarakPapan[i];
		}
	}

	private Vector3 PosisiMejaBerdiri(int i)
	{
		int depan = (_jumlah + 1) / 2;
		int baris = i < depan ? 0 : 1;
		int kolom = i < depan ? i : i - depan;
		int isiBaris = baris == 0 ? depan : _jumlah - depan;

		float x = (kolom - (isiBaris - 1) / 2f) * 0.5f;
		float z = baris == 0 ? 0.3f : -0.3f;

		return new Vector3(x, TinggiMeja, z);
	}

	private void PeriksaTerisi()
	{
		int terisi = 0;
		int salah = 0;

		foreach (SlotLukisan s in _target)
		{
			if (s.Isi == null)
			{
				continue;
			}

			terisi++;

			if (s.Isi.Id != s.IdBenar)
			{
				salah++;
			}
		}

		if (terisi < _jumlah)
		{
			Pesan("Tersimpan (" + terisi + "/" + _jumlah + ")", Colors.White);
			return;
		}

		_selesai = true;
		_jam.Text = "";
		Pesan("", Colors.White);

		// semua papan muncul lagi sebagai kunci jawaban
		foreach (Node3D papan in _papan.Values)
		{
			papan.Visible = true;
		}

		int bintang = 1;

		if (salah == 0)
		{
			bintang = 3;
		}
		else if (salah >= _jumlah)
		{
			bintang = 0;
		}
		else if (salah <= 2)
		{
			bintang = 2;
		}

		LevelSelesai?.Invoke();

		string gambar = new string('★', bintang) + new string('☆', 3 - bintang);
		string rincian = "Benar " + (_jumlah - salah) + " dari " + _jumlah;

		if (_level == 1)
		{
			TampilkanPopup(
				gambar,
				rincian,
				"Lanjut",
				() => { },
				bisaUlang: true
			);
		}
		else
		{
			TampilkanPopup(
				gambar,
				rincian,
				"Ulang",
				Ulangi,
				bisaKeluar: true
			);
		}
	}

	private async void PenjagaLewat()
	{
		_jam.Text = "";

		var aset = GD.Load<PackedScene>(AsetPenjaga);

		if (aset != null)
		{
			var penjaga = aset.Instantiate<Node3D>();
			_akarLevel.AddChild(penjaga);
			penjaga.Position = new Vector3(0, 0, 4.4f);
			penjaga.RotationDegrees = new Vector3(0, 180, 0);

			Tween jalan = penjaga.CreateTween();
			jalan.TweenProperty(penjaga, "position", new Vector3(0, 0, 1.8f), 1.5f);
			jalan.TweenProperty(penjaga, "rotation_degrees:y", 90.0f, 0.3f);
			jalan.TweenProperty(penjaga, "position", new Vector3(3, 0, 1.8f), 1.8f);

			await ToSignal(jalan, Tween.SignalName.Finished);
		}

		Pesan("", Colors.White);

		TampilkanPopup(
			"☆☆☆",
			"Waktu habis sebelum semua benda kembali",
			"Ulang",
			Ulangi,
			bisaKeluar: true
		);
	}

	private void Ulangi()
	{
		if (LevelGagal != null)
		{
			LevelGagal.Invoke();
		}
		else
		{
			GetTree().ReloadCurrentScene();
		}
	}

	// tampilan sementara, bisa diganti UI buatan tim
	private void TampilkanPopup(
		string judul,
		string isi,
		string tombol,
		Action aksi,
		bool bisaUlang = false,
		bool bisaKeluar = false)
	{
		GetParent().ProcessMode = ProcessModeEnum.Disabled;
		Input.MouseMode = Input.MouseModeEnum.Visible;

		_popup = new CanvasLayer();
		_popup.ProcessMode = ProcessModeEnum.Always;
		AddChild(_popup);

		var tengah = new CenterContainer();
		_popup.AddChild(tengah);
		tengah.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);

		var panel = new PanelContainer();
		tengah.AddChild(panel);

		var jarak = new MarginContainer();
		jarak.AddThemeConstantOverride("margin_left", 40);
		jarak.AddThemeConstantOverride("margin_right", 40);
		jarak.AddThemeConstantOverride("margin_top", 30);
		jarak.AddThemeConstantOverride("margin_bottom", 30);
		panel.AddChild(jarak);

		var kolom = new VBoxContainer();
		kolom.AddThemeConstantOverride("separation", 20);
		jarak.AddChild(kolom);

		kolom.AddChild(BuatTulisan(judul, 48));
		kolom.AddChild(BuatTulisan(isi, 22));

		kolom.AddChild(BuatTombol(tombol, () =>
		{
			TutupPopup();
			aksi();
		}));

		if (bisaUlang)
		{
			kolom.AddChild(BuatTombol("Coba lagi", Ulangi));
		}

		if (bisaKeluar)
		{
			kolom.AddChild(BuatTombol("Keluar", Keluar));
		}
	}

	private Label BuatTulisan(string isi, int ukuran)
	{
		var label = new Label();
		label.Text = isi;
		label.HorizontalAlignment = HorizontalAlignment.Center;
		label.AddThemeFontSizeOverride("font_size", ukuran);
		return label;
	}

	private Button BuatTombol(string isi, Action aksi)
	{
		var tombol = new Button();
		tombol.Text = isi;
		tombol.AddThemeFontSizeOverride("font_size", 24);
		tombol.Pressed += () => aksi();
		return tombol;
	}

	private void Keluar()
	{
		TutupPopup();
		LevelKeluar?.Invoke();
	}

	private void TutupPopup()
	{
		_popup.QueueFree();
		GetParent().ProcessMode = ProcessModeEnum.Inherit;
		Input.MouseMode = Input.MouseModeEnum.Captured;
	}
}
