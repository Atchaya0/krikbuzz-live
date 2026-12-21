from app.predictions import bucket_for, points_for

def test_buckets():
    assert [bucket_for(n) for n in (0,5,6,10,11,100)] == ["0-5","0-5","6-10","6-10","11+","11+"]
    assert [points_for("0-5", n) for n in (5,6,11)] == [10,3,0]
