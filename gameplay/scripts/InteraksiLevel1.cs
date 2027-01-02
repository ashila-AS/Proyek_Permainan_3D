using System.Collections.Generic;
using Godot;

// Level 1: 3 lukisan, tanpa batas waktu
public partial class Interaksi
{
	private void SiapkanLevel1()
	{
		_level = 1;
		_jumlah = 3;
		Pesan("Amati semua lukisan, lalu tekan E di meja", Colors.White);
	}

	private void PilihSlotLevel1(List<SlotLukisan> semua)
	{
		semua.RemoveAll(s =>
			s.Name != "Utara1"
			&& s.Name != "Utara3"
			&& s.Name != "Barat2");
	}

	private Vector3 PosisiMejaLevel1(int i)
	{
		return new Vector3((i - 1) * 0.66f, TinggiMeja, 0);
	}

	private void PeriksaLevel1(Lukisan l, SlotLukisan slot)
	{
		int cocok = 0;

		foreach (SlotLukisan s in _target)
		{
			if (s.Isi == null || s.Isi.Id != s.IdBenar)
			{
				continue;
			}

			s.Isi.BisaDiambil = false;
			cocok++;

			if (_papan.ContainsKey(s))
			{
				_papan[s].Visible = true;
			}
		}

		string hitung = " (" + cocok + "/" + _jumlah + ")";

		if (cocok == _jumlah)
		{
			_selesai = true;
			Pesan("LEVEL 1 SELESAI!", Colors.Gold);
			LevelSelesai?.Invoke();
		}
		else if (l.Id == slot.IdBenar)
		{
			Pesan("Benar!" + hitung, Colors.LightGreen);
		}
		else
		{
			Pesan("Belum tepat, tekan E untuk mengambil lagi" + hitung, Colors.Orange);
		}
	}
}
