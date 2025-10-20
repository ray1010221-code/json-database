# class Point:
#     def __init__(self, x, y):
#         self.x=x
#         self.y=y
#     def show(self):
#         print(self.x,self.y)
#     def distance(self,targeX,targeY):
#         return(((self.x-targeX)**2)+((self.y-targeY))**2)**0.5
# p=Point(3,4)
# print(p.distance(0,0))
# p.show()
class File:
    def __init__(self,name):
        self.name=name
        self.file=None
    def open (self):
        self.file=open(self.name,mode="r",encoding="utf-8")
    def read(self):
        return self.file.read()
f1=File("data1.txt")
f1.open()
data=f1.read()
print(data)
f2=File("data2.txt")
f2.open()
data=f2.read()
print(data)